"""
Thermal Node Component for District Heating Networks

Models network nodes where:
- Multiple pipes connect
- Heat producers inject heat
- Heat consumers extract heat
- Temperatures are mixed via enthalpy balance
- Mass flow is balanced at every node

Unified physics â€” no brownfield/greenfield distinction:
- T_supply and T_return are always Var (calculated, never fixed params)
- pressure_supply and pressure_return are Var (propagated from upstream)
- All node types (producer, consumer, junction) use the same constraint structure
- Node type only controls which component variables are linked

Author: CALION Development Team
"""

import json
import logging
import math
import os
from pathlib import Path
from typing import Any

_PRESSURE_WIDENING_PATH = (
    Path(__file__).resolve().parents[3] / "configs" / "paper_2" / "pressure_relief_widening.json"
)
_PRESSURE_WIDENING_CACHE: dict | None = None


def _pressure_relief_widening() -> dict:
    """Load the fixed per-node pressure-relief widening table (2026-09-22, B1b).

    One JSON file, loaded once, IDENTICAL for every scenario (never re-derived per run) -- see
    configs/paper_2/pressure_relief_widening.json for provenance/derivation rule.
    """
    global _PRESSURE_WIDENING_CACHE
    if _PRESSURE_WIDENING_CACHE is None:
        try:
            _PRESSURE_WIDENING_CACHE = (
                json.loads(_PRESSURE_WIDENING_PATH.read_text(encoding="utf-8")).get("nodes", {})
            )
        except FileNotFoundError:
            _PRESSURE_WIDENING_CACHE = {}
    return _PRESSURE_WIDENING_CACHE

try:
    import pyomo.environ as pyo
    HAVE_PYOMO = True
except ImportError:
    HAVE_PYOMO = False
    pyo = None

from ..component import BaseComponent
from ..registry import register_component
from ..state_constraints import (
    enforce_supply_ge_return_temperature,
    enforce_minimum_pressure,
)
from ..utils.mccormick import add_mccormick_constraints as _mccormick

logger = logging.getLogger(__name__)


@register_component("thermal_node")
class ThermalNodeBlock(BaseComponent):
    """
    Node in thermal network representing a connection point.

    Node Types:
    - producer (or plant): Heat production (HPs, generators) â€” no incoming pipes
    - consumer: Heat consumption (demand zones) â€” linked to Q_demand timeseries
    - junction: Pipe branching point â€” no demand, only mass balance

    Unified Physics (identical for all node types):
    - Mass balance:     Î£ m_dot_in[t] = Î£ m_dot_out[t] + m_dot_demand[t]
    - Enthalpy balance: T_supply[t] Ã— Î£ m_dot_in[t] = Î£ (m_dot_in[t] Ã— T_supply_out_pipe[t])
      (linearised mixing law â€” valid for constant cp)
    - Pressure: pressure_supply and pressure_return are Var, linked by network_manager

    Variables (per timestep t):
        - T_supply[t]:        Supply temperature at node (Â°C) â€” always a Var
        - T_return[t]:        Return temperature at node (Â°C) â€” always a Var (or Param for consumer)
        - pressure_supply[t]: Supply pressure at node (bar) â€” Var
        - pressure_return[t]: Return pressure at node (bar) â€” Var
        - m_dot_demand[t]:    Consumer mass flow demand (kg/s) â€” consumer nodes only
        - Q_demand[t]:        Consumer heat demand (MW) â€” consumer nodes only (Param)
    """

    @staticmethod
    def validate_config(config: dict[str, Any]) -> None:
        """Validate thermal node configuration."""
        required = ['id', 'type']
        for field in required:
            if field not in config:
                raise ValueError(f"ThermalNode config missing required field: {field}")

        # Accept 'plant' as alias for 'producer', 'mixed' for producer+consumer
        valid_types = ['producer', 'plant', 'consumer', 'junction', 'mixed']
        if config['type'] not in valid_types:
            raise ValueError(f"Node {config['id']}: type must be one of {valid_types}")

        if config['type'] in ('consumer', 'mixed'):
            if 'demand_fraction' not in config and 'demand_profile' not in config and 'consumers' not in config:
                raise ValueError(
                    f"Consumer node {config['id']}: must specify demand_fraction, demand_profile, or consumers"
                )

    @staticmethod
    def attach(model, time_set, config: dict[str, Any], buses: dict, network_pipes: dict) -> dict[str, Any]:
        """
        Attach thermal node to Pyomo model.

        Args:
            model: Pyomo ConcreteModel
            time_set: Set of timesteps
            config: Node configuration dict
            buses: Dict of bus components
            network_pipes: Dict of pipe components connected to this node

        Returns:
            Dict with variable references and metadata
        """
        node_id = config['id']
        prefix = node_id.upper().replace('-', '_')
        # Normalise 'plant' â†’ 'producer' for unified handling
        node_type = config['type']
        if node_type == 'plant':
            node_type = 'producer'

        logger.info(f"Attaching thermal node: {node_id} (type: {node_type})")

        # ============================================================
        # PARAMETERS
        # ============================================================

        cp_water = 4.186  # kJ/(kgÂ·K)
        supply_temp_nominal_c = config.get('supply_temp_nominal_c', 90.0)
        supply_temp_dict = config.get('supply_temp_dict')
        return_temp_c = config.get('return_temp_c', 50.0)
        pressure_nominal_bar = config.get('pressure_nominal_supply_bar', 10.0)

        # ============================================================
        # IDENTIFY CONNECTED PIPES
        # ============================================================

        incoming_pipes = []
        outgoing_pipes = []

        for pipe_id, pipe_info in network_pipes.items():
            if pipe_info['to_node'] == node_id:
                incoming_pipes.append(pipe_id)
            if pipe_info['from_node'] == node_id:
                outgoing_pipes.append(pipe_id)

        logger.info(
            f"  Node {node_id}: {len(incoming_pipes)} incoming, {len(outgoing_pipes)} outgoing pipes"
        )

        # ============================================================
        # VARIABLES
        # ============================================================

        # Temperature bounds
        supply_temp_min = min(60, supply_temp_nominal_c - 30)
        supply_temp_max = max(130, supply_temp_nominal_c + 10)
        return_temp_min = 30
        return_temp_max = max(90, return_temp_c + 20)

        # T_supply: Var by default, but fixed Param in MILP-linearized mode
        milp_linearize_temp = config.get('temperature_linearize')
        if milp_linearize_temp is None:
            milp_linearize_temp = config.get('milp_linearize', False)

        # L3+ spatial temperature propagation (2026-07-08): 'temperature_propagation_active'
        # is the GLOBAL on/off flag, 'temperature_propagation_var' is this node's OWN
        # classification from network_manager.py's _classify_node_temperature_mode
        # (single source of truth, shared with pipe_pair.py's is_source_pipe/L3+
        # gating so the two phases can never disagree about a given node).
        _l3plus_active = bool(config.get('temperature_propagation_active', False))
        _l3plus_node_var = bool(config.get('temperature_propagation_var', False))

        if not milp_linearize_temp:
            # NLP mode: unchanged, always a Var.
            setattr(model, f'{prefix}_T_supply',
                    pyo.Var(time_set, domain=pyo.NonNegativeReals,
                           bounds=(supply_temp_min, supply_temp_max)))
        elif _l3plus_active:
            # L3+ on for this network: every node is explicitly classified.
            # Var-classified nodes propagate spatially (mixing constraint added
            # below); everything else (roots/anchors, bidirectional-adjacent
            # nodes) gets a Param -- including 'producer' type, unlike the
            # legacy branch below, where producer nodes always got a Var.
            if _l3plus_node_var:
                setattr(model, f'{prefix}_T_supply',
                        pyo.Var(time_set, domain=pyo.NonNegativeReals,
                               bounds=(supply_temp_min, supply_temp_max)))
            elif supply_temp_dict and isinstance(supply_temp_dict, dict):
                setattr(model, f'{prefix}_T_supply',
                        pyo.Param(time_set, initialize=supply_temp_dict, mutable=True))
            else:
                setattr(model, f'{prefix}_T_supply',
                        pyo.Param(time_set, initialize=supply_temp_nominal_c, mutable=True))
        elif node_type in ('consumer', 'junction', 'mixed'):
            # Legacy MILP mode (L3+ off entirely): fix supply temperature (still
            # a Param -> no bilinear products either way) -- per-timestep
            # heating-curve dict when available, exactly mirroring how
            # pipe_pair.py initializes its own T_supply_in/T_supply_out (see
            # BUGFIX note in network_manager.py's _attach_all_nodes). Falls back
            # to the flat nominal value only if network_manager didn't provide a
            # dict (e.g. copperplate/legacy path). Unchanged from pre-2026-07-08.
            if supply_temp_dict and isinstance(supply_temp_dict, dict):
                setattr(model, f'{prefix}_T_supply',
                        pyo.Param(time_set, initialize=supply_temp_dict, mutable=True))
            else:
                setattr(model, f'{prefix}_T_supply',
                        pyo.Param(time_set, initialize=supply_temp_nominal_c, mutable=True))
        else:
            # Legacy gap (pre-2026-07-08, deliberately left as-is when L3+ is
            # off): 'producer'-type nodes always got a free Var here, anchored
            # externally (if at all) by network_manager's anchored_source_nodes.
            setattr(model, f'{prefix}_T_supply',
                    pyo.Var(time_set, domain=pyo.NonNegativeReals,
                           bounds=(supply_temp_min, supply_temp_max)))
        T_supply = getattr(model, f'{prefix}_T_supply')

        # T_return: Param for constant consumer return temps, Var otherwise
        return_model_mode = str(config.get('return_model_mode', 'legacy')).strip().lower()
        if return_model_mode not in ('legacy', 'stateful_v2'):
            return_model_mode = 'legacy'
        stateful_return_v2 = bool(
            return_model_mode == 'stateful_v2' and node_type in ('consumer', 'mixed')
        )
        return_temp_profile = config.get('return_temp_profile', None)
        return_temp_range = config.get('return_temp_range', None)
        return_temp_load_factor = config.get('return_temp_load_factor', 0.0)
        return_temp_ref_profile = config.get('return_temp_ref_profile', None)
        return_temp_band_profile = config.get('return_temp_band_profile', None)
        return_temp_band_c = float(config.get('return_temp_band_c', 0.0) or 0.0)
        return_temp_ref_shift_c = float(config.get('return_temp_ref_shift_c', 0.0) or 0.0)
        return_temp_max_step_c = float(config.get('return_temp_max_step_c', 0.0) or 0.0)
        return_temp_soft_anchor_enabled = bool(config.get('return_temp_soft_anchor_enabled', False))
        return_temp_soft_anchor_weight_frame = float(
            config.get('return_temp_soft_anchor_weight_frame', 1200.0) or 1200.0
        )
        return_temp_soft_anchor_weight_load = float(
            config.get('return_temp_soft_anchor_weight_load', 400.0) or 400.0
        )
        return_temp_soft_anchor_weight_frame = max(0.0, return_temp_soft_anchor_weight_frame)
        return_temp_soft_anchor_weight_load = max(0.0, return_temp_soft_anchor_weight_load)
        return_state_penalty = float(config.get('return_state_penalty_eur_per_c', 2500.0) or 2500.0)
        return_link_penalty = float(config.get('return_link_penalty_eur_per_c', 5000.0) or 5000.0)
        flow_anchor_penalty = float(config.get('flow_anchor_penalty_eur_per_kg_s', 0.0) or 0.0)
        return_state_penalty = max(0.0, return_state_penalty)
        return_link_penalty = max(0.0, return_link_penalty)
        flow_anchor_penalty = max(0.0, flow_anchor_penalty)
        if node_id == 'j_1':
            return_temp_ref_shift_c = float(max(-6.0, min(6.0, return_temp_ref_shift_c)))

        if stateful_return_v2:
            t_ret_min = 30.0
            t_ret_max = 80.0
            if isinstance(return_temp_range, (list, tuple)) and len(return_temp_range) >= 2:
                try:
                    t_ret_min = float(max(30.0, min(80.0, float(return_temp_range[0]))))
                    t_ret_max = float(max(t_ret_min + 0.1, min(80.0, float(return_temp_range[1]))))
                except Exception:
                    t_ret_min, t_ret_max = 30.0, 80.0
            setattr(
                model,
                f'{prefix}_T_return',
                pyo.Var(time_set, domain=pyo.NonNegativeReals, bounds=(t_ret_min, t_ret_max)),
            )
            logger.info(
                f"    Node {node_id}: stateful_v2 return model active "
                f"(T_return in [{t_ret_min:.1f}, {t_ret_max:.1f}] C)"
            )
        elif node_type in ('consumer', 'mixed') and return_temp_profile is not None:
            # Explicit time-varying profile â†’ Param
            def return_temp_init(m, t):
                return return_temp_profile.get(t, return_temp_profile.get(str(t), return_temp_c))
            setattr(model, f'{prefix}_T_return',
                    pyo.Param(time_set, initialize=return_temp_init, mutable=True))
            logger.info(
                f"    Node {node_id}: using return temp profile "
                f"(range: {min(return_temp_profile.values()):.1f}-"
                f"{max(return_temp_profile.values()):.1f}Â°C)"
            )
        elif node_type in ('consumer', 'mixed') and return_temp_range is None and return_temp_load_factor == 0:
            # Constant return temperature â†’ Param
            setattr(model, f'{prefix}_T_return',
                    pyo.Param(time_set, initialize=return_temp_c, mutable=True))
        else:
            # Variable return temperature (load-dependent or all non-consumer nodes)
            T_ret_min = return_temp_range[0] if return_temp_range else return_temp_min
            T_ret_max = return_temp_range[1] if return_temp_range else return_temp_max
            setattr(model, f'{prefix}_T_return',
                    pyo.Var(time_set, domain=pyo.NonNegativeReals,
                           bounds=(T_ret_min, T_ret_max)))
        T_return = getattr(model, f'{prefix}_T_return')

        # Pressure variables â€” always Var, values propagated by network_manager
        setattr(model, f'{prefix}_pressure_supply',
                pyo.Var(time_set, domain=pyo.NonNegativeReals,
                       bounds=(0, pressure_nominal_bar * 2.0)))
        setattr(model, f'{prefix}_pressure_return',
                pyo.Var(time_set, domain=pyo.NonNegativeReals,
                       bounds=(0, pressure_nominal_bar * 2.0)))
        pressure_supply = getattr(model, f'{prefix}_pressure_supply')
        pressure_return = getattr(model, f'{prefix}_pressure_return')

        # Demand variables (consumer nodes only)
        Q_demand = None
        m_dot_demand = None
        Q_demand_slack = None
        lateral_P_pump = None

        if node_type in ('consumer', 'mixed'):
            allow_heat_demand_slack = bool(config.get('allow_heat_demand_slack', False))
            max_heat_demand_slack_frac = float(config.get('max_heat_demand_slack_frac', 0.0) or 0.0)
            max_heat_demand_slack_frac = max(0.0, min(max_heat_demand_slack_frac, 1.0))
            max_heat_demand_slack_abs_mw = float(config.get('max_heat_demand_slack_abs_mw', 0.0) or 0.0)
            max_heat_demand_slack_abs_mw = max(0.0, max_heat_demand_slack_abs_mw)
            demand_slack_penalty = float(config.get('demand_slack_penalty_eur_per_mwh', 1e6) or 1e6)
            consumers_list = config.get('consumers') or []
            n_consumers = len(consumers_list)

            if n_consumers > 1:
                # Multi-consumer: create per-consumer Q_demand_{i} Params and m_dot_demand_{i} Vars
                for i in range(n_consumers):
                    _heatd_attr = f'heatd_{node_id}_{i}'
                    if hasattr(model, _heatd_attr):
                        _h = getattr(model, _heatd_attr)
                        def _demand_init(m, t, _hh=_h):
                            return pyo.value(_hh[t])
                        setattr(model, f'{prefix}_Q_demand_{i}',
                                pyo.Param(time_set, initialize=_demand_init))
                    else:
                        raise ValueError(
                            f"Consumer node {node_id}: no heatd_{node_id}_{i} param found on model"
                        )
                    setattr(model, f'{prefix}_m_dot_demand_{i}',
                            pyo.Var(time_set, domain=pyo.NonNegativeReals))

                # Aggregate Q_demand Param = sum of per-consumer demands.
                # network_manager constraint rules expect a subscriptable Q_demand[t].
                # Must be created before m_dot_demand so _mdot_ub can use Q_demand.
                def _q_agg_init(m, t, _pfx=prefix, _n=n_consumers):
                    return sum(pyo.value(getattr(m, f'{_pfx}_Q_demand_{ii}')[t])
                               for ii in range(_n))
                setattr(model, f'{prefix}_Q_demand',
                        pyo.Param(time_set, initialize=_q_agg_init))
                Q_demand = getattr(model, f'{prefix}_Q_demand')

                # Compute UB for aggregate m_dot_demand (same logic as single-consumer)
                _dT_min = max(supply_temp_min - return_temp_c, 5.0)
                _cp_mw = cp_water / 1000
                _q_peak = max(
                    (pyo.value(Q_demand[t]) for t in time_set),
                    default=10.0
                )
                _mdot_ub = _v12_mdot_ub(prefix, _q_peak / (_cp_mw * _dT_min) * 1.5)

                # Aggregate m_dot_demand = sum of per-consumer flows
                setattr(model, f'{prefix}_m_dot_demand',
                        pyo.Var(time_set, domain=pyo.NonNegativeReals, bounds=(0, _mdot_ub)))
                m_dot_demand = getattr(model, f'{prefix}_m_dot_demand')

                def _m_dot_sum_rule(m, t, _n=n_consumers, _pfx=prefix):
                    return getattr(m, f'{_pfx}_m_dot_demand')[t] == sum(
                        getattr(m, f'{_pfx}_m_dot_demand_{ii}')[t] for ii in range(_n)
                    )
                setattr(model, f'{prefix}_m_dot_demand_sum',
                        pyo.Constraint(time_set, rule=_m_dot_sum_rule))

            else:
                # Single-consumer: explicit demand_profile overrides heatd params when provided.
                _node_heatd_attr = f'heatd_{node_id}'
                _demand_fraction = float(config.get('demand_fraction', 1.0) or 1.0)
                _min_demand_mw = float(config.get('min_demand_mw', 0.0) or 0.0)
                _min_demand_only_when_positive = bool(
                    config.get('min_demand_only_when_positive', False)
                )

                def _apply_demand_floor(q_raw, _q_min=_min_demand_mw, _only_pos=_min_demand_only_when_positive):
                    q_val = max(0.0, float(q_raw))
                    if _q_min <= 0.0:
                        return q_val
                    if _only_pos and q_val <= 0.0:
                        return 0.0
                    return max(q_val, _q_min)

                if 'demand_profile' in config:
                    demand_profile = config['demand_profile']

                    def demand_init(m, t, _prof=demand_profile, _frac=_demand_fraction):
                        q_raw = _prof.get(t, _prof.get(str(t), 0.0))
                        return _apply_demand_floor(q_raw * _frac)

                    setattr(model, f'{prefix}_Q_demand',
                            pyo.Param(time_set, initialize=demand_init))
                elif hasattr(model, _node_heatd_attr):
                    # Prefer node-specific demand param (avoids triple-counting when multiple
                    # consumer nodes reference the same demand column -- m.heatd is their sum)
                    _node_heatd = getattr(model, _node_heatd_attr)
                    def demand_init(m, t, _h=_node_heatd, _frac=_demand_fraction):
                        return _apply_demand_floor(pyo.value(_h[t]) * _frac)
                    setattr(model, f'{prefix}_Q_demand',
                            pyo.Param(time_set, initialize=demand_init))
                elif hasattr(model, 'heatd'):
                    def demand_init(m, t, _frac=_demand_fraction):
                        return _apply_demand_floor(pyo.value(m.heatd[t]) * _frac)
                    setattr(model, f'{prefix}_Q_demand',
                            pyo.Param(time_set, initialize=demand_init))
                else:
                    raise ValueError(f"Consumer node {node_id}: no demand data available")

                Q_demand = getattr(model, f'{prefix}_Q_demand')

                # Compute upper bound on m_dot_demand for McCormick relaxation quality.
                # Without an explicit UB the bilinear product m_dot_demand Ã— T_supply has
                # only a one-sided McCormick envelope, making BQP cuts ineffective.
                # UB = peak_Q / (cp/1000 Ã— Î”T_min) where Î”T_min = T_supply_min - T_return.
                _dT_min = max(supply_temp_min - return_temp_c, 5.0)  # at least 5Â°C
                _cp_mw = cp_water / 1000
                _q_peak = max(
                    (pyo.value(Q_demand[t]) for t in time_set),
                    default=10.0
                )
                _mdot_ub = _v12_mdot_ub(prefix, _q_peak / (_cp_mw * _dT_min) * 1.5)  # 50% safety margin

                setattr(model, f'{prefix}_m_dot_demand',
                        pyo.Var(time_set, domain=pyo.NonNegativeReals, bounds=(0, _mdot_ub)))
                m_dot_demand = getattr(model, f'{prefix}_m_dot_demand')

            if (
                allow_heat_demand_slack
                and Q_demand is not None
                and (max_heat_demand_slack_frac > 0.0 or max_heat_demand_slack_abs_mw > 0.0)
            ):
                def _demand_slack_bounds(
                    m, t, _Q=Q_demand, _frac=max_heat_demand_slack_frac, _abs=max_heat_demand_slack_abs_mw
                ):
                    q_t = 0.0
                    try:
                        q_t = max(0.0, float(pyo.value(_Q[t])))
                    except Exception:
                        q_t = 0.0
                    return (0.0, max(_frac * q_t, _abs))

                setattr(
                    model,
                    f'{prefix}_Q_demand_slack',
                    pyo.Var(time_set, domain=pyo.NonNegativeReals, bounds=_demand_slack_bounds),
                )
                Q_demand_slack = getattr(model, f'{prefix}_Q_demand_slack')
                if not hasattr(model, 'demand_slack_penalty_terms'):
                    model.demand_slack_penalty_terms = []
                model.demand_slack_penalty_terms.append((Q_demand_slack, demand_slack_penalty))
                logger.info(
                    f"    Node {node_id}: demand slack enabled "
                    f"(max {max_heat_demand_slack_frac:.1%} or {max_heat_demand_slack_abs_mw:.4f} MW, "
                    f"penalty={demand_slack_penalty:.0e} â‚¬/MWh)"
                )

            # Valve differential pressure â€” absorbs excess pump head at consumer stations.
            delta_p_min_station = config.get('delta_p_min_consumer_bar', 0.7)
            setattr(model, f'{prefix}_delta_p_valve',
                    pyo.Var(time_set, domain=pyo.NonNegativeReals, bounds=(0, 20.0)))
            delta_p_valve_var = getattr(model, f'{prefix}_delta_p_valve')

            # Real-DXF-derived "last mile" service-lateral loss (2026-07-29,
            # see memory project_memmingen_pump_pressure_study): the pipe run
            # from THIS trunk node to each individual real Uebergabestation was
            # previously unmodeled entirely (only the station's own internal
            # delta_p_min_consumer_bar loss was charged). Opt-in -- only active
            # when both `pressure.lateral_length_m` and `n_transfer_stations`
            # are set on this node; existing configs without them are
            # byte-for-byte unaffected (no new Vars/constraints created).
            #
            # Convex (friction loss ~ flow^2) function of THIS node's own
            # per-station share of flow (m_dot_demand / n_transfer_stations,
            # since each real lateral only ever carries its own station's
            # flow, not the whole node's aggregate). Represented as a plain
            # weighted-breakpoint combination -- NO binaries/SOS2. This is
            # exact (not just a bound) here because it is only ever used
            # (a) on the RHS of a ">=" pressure-floor requirement and (b) as
            # a MW term the objective minimizes via the electricity bus: for
            # a convex function used exclusively in directions the optimizer
            # wants to minimize, an unrestricted convex combination of
            # breakpoints can never do better than the true adjacent-segment
            # secant, so the LP relaxation reproduces the correct PWL value
            # without any integer variables (see the memory entry for the
            # full argument). Same friction-loss form as pipe_pair.py /
            # the pressure-study notebook's add_low_flow_tangents().
            lateral_dp_extra = None
            _pressure_cfg_for_lateral = config.get('pressure', {}) or {}
            _lateral_length_m = float(_pressure_cfg_for_lateral.get('lateral_length_m', 0.0) or 0.0)
            _n_stations_lateral = int(config.get('n_transfer_stations', 0) or 0)
            if (
                _lateral_length_m > 0
                and _n_stations_lateral > 0
                and config.get('pressure_drop_enabled', False)
            ):
                _rho_lat = 1000.0
                _f_lat = 0.02
                _eta_lat = float(config.get('pump_efficiency', 0.75) or 0.75)
                _dn_lat_mm = float(config.get('lateral_diameter_mm', 32.0) or 32.0)
                _d_inner_lat = _dn_lat_mm / 1000.0 * 0.94
                _area_lat = math.pi * (_d_inner_lat / 2.0) ** 2

                def _dp_lat_bar(_m, _L=_lateral_length_m, _D=_d_inner_lat, _A=_area_lat,
                                 _f=_f_lat, _rho=_rho_lat):
                    _v = _m / (_rho * _A)
                    return _f * (_L / _D) * (_rho / 2.0) * _v ** 2 / 1e5

                def _p_pump_lat_mw(_m, _dp_bar_val, _rho=_rho_lat, _eta=_eta_lat):
                    return _dp_bar_val * 1e5 * _m / (_rho * _eta * 1e6)

                _m_station_ub = max(_mdot_ub / _n_stations_lateral, 1e-6)
                # Breakpoints biased toward low flow (most stations run well
                # below design capacity most hours -- same rationale as the
                # notebook's add_low_flow_tangents()). Real per-station flow
                # sits almost entirely in the bottom ~10-15% of _m_station_ub
                # (a generous McCormick-driven safety-margin ceiling, ~50%
                # over peak -- NOT a realistic design point), so accuracy is
                # governed entirely by the low-end resolution.
                #
                # 2026-08-06: REDUCED 11 -> 6 points for 8760 h campaign
                # tractability. At 15 nodes x 8760 h the weight Vars dominate
                # the added continuous-column count; 11 pts nearly doubled the
                # model's continuous vars (see baseline: MM-S0-HK0 was already
                # a 24 h / 2.5%-gap unit-commitment solve). This set keeps a
                # breakpoint AT 0.15 (the operating peak) so accuracy where it
                # matters is preserved: verified max abs error in the 0-15%
                # operating band = 0.0020 x dp@ceiling (~0.004 bar at the
                # worst node j_12/DN65), vs 0.0009 for 11 pts -- both far
                # below the network's multi-bar pressure scale. The coarse
                # high-end segment [0.4,1.0] only OVERestimates the convex
                # loss (secant above curve), which is a safe/conservative
                # floor for flows that in practice never reach the ceiling.
                # Earlier densify note (2026-07-29, 6->11) is superseded: it
                # optimised accuracy without the 8760 h var-count constraint.
                _fracs = (0.0, 0.02, 0.06, 0.15, 0.4, 1.0)
                _breakpoints = [_frac * _m_station_ub for _frac in _fracs]
                _K = len(_breakpoints)
                _dp_at_bp = [_dp_lat_bar(_m) for _m in _breakpoints]
                _pp_at_bp = [_p_pump_lat_mw(_m, _dp) for _m, _dp in zip(_breakpoints, _dp_at_bp)]

                setattr(model, f'{prefix}_lateral_w',
                        pyo.Var(time_set, range(_K), domain=pyo.NonNegativeReals, bounds=(0, 1)))
                lateral_w = getattr(model, f'{prefix}_lateral_w')

                setattr(model, f'{prefix}_lateral_w_sum',
                        pyo.Constraint(time_set, rule=lambda m, t, _w=lateral_w, _kk=_K: (
                            sum(_w[t, k] for k in range(_kk)) == 1.0
                        )))

                setattr(model, f'{prefix}_lateral_flow_link',
                        pyo.Constraint(time_set, rule=lambda m, t, _w=lateral_w, _bp=_breakpoints,
                                       _kk=_K, _md=m_dot_demand, _n=_n_stations_lateral: (
                            _md[t] == _n * sum(_w[t, k] * _bp[k] for k in range(_kk))
                        )))

                lateral_dp_extra = pyo.Var(time_set, domain=pyo.NonNegativeReals)
                setattr(model, f'{prefix}_lateral_dp_extra', lateral_dp_extra)
                setattr(model, f'{prefix}_lateral_dp_extra_def',
                        pyo.Constraint(time_set, rule=lambda m, t, _dp=lateral_dp_extra, _w=lateral_w,
                                       _vals=_dp_at_bp, _kk=_K: (
                            _dp[t] == sum(_w[t, k] * _vals[k] for k in range(_kk))
                        )))

                # Tie-break (2026-07-30, real bug found via pandapipes/hand-
                # calc cross-check): the "convex combination needs no SOS2"
                # argument is only exact if the solver actually has an
                # incentive to tighten these weights toward the adjacent-
                # breakpoint secant -- but lateral_dp_extra/P_pump are so
                # numerically tiny (a few kW) next to the campaign's dominant
                # energy costs that a routine MIP gap (2-5%) can leave them
                # "good enough" with weights spread across NON-adjacent
                # breakpoints -- a valid convex combination (flow-link still
                # satisfied) but a hugely inflated interpolated value.
                # Confirmed empirically: 3.44 bar reported vs. 0.41 bar true
                # at the same solved flow (8.4x), up to 23.6x seen elsewhere
                # in a full week (project_memmingen_pump_pressure_study
                # memory has the full diagnosis). Since lateral_dp_extra and
                # lateral_P_pump share the SAME weights, tie-breaking just
                # this one Var fixes both. Opt-in scale, independent of
                # pressure_regularization_epsilon (different variable, bar
                # units, needs its own tuning -- not assumed transferable).
                if not hasattr(model, 'lateral_tiebreak_terms'):
                    model.lateral_tiebreak_terms = []
                _lat_tiebreak_eps = float(
                    config.get('lateral_tiebreak_epsilon', 0.01) or 0.0
                )
                if _lat_tiebreak_eps > 0:
                    model.lateral_tiebreak_terms.append((lateral_dp_extra, _lat_tiebreak_eps))

                # NOTE: _pp_at_bp is ONE representative lateral's own pump work
                # (evaluated at its own per-station flow share). The node's
                # TOTAL electrical draw is n_transfer_stations of these in
                # parallel, each independently consuming that same order of
                # work -- multiply by n_stations_lateral to get the real
                # node-level contribution (this does NOT apply to
                # lateral_dp_extra above: pressure differential doesn't sum
                # across parallel branches, only pump ELECTRICAL POWER does).
                lateral_P_pump = pyo.Var(time_set, domain=pyo.NonNegativeReals)
                setattr(model, f'{prefix}_P_pump_lateral', lateral_P_pump)
                setattr(model, f'{prefix}_P_pump_lateral_def',
                        pyo.Constraint(time_set, rule=lambda m, t, _pp=lateral_P_pump, _w=lateral_w,
                                       _vals=_pp_at_bp, _kk=_K, _n=_n_stations_lateral: (
                            _pp[t] == _n * sum(_w[t, k] * _vals[k] for k in range(_kk))
                        )))

                # Log at a REALISTIC representative per-station flow (25 kWth,
                # the system-average-derived assumption used to size this
                # feature -- see memory project_memmingen_pump_pressure_study),
                # not at _breakpoints[-1] (the node's McCormick-driven m_dot_ub
                # ceiling / n_stations, a generous safety-margin extreme that
                # is rarely if ever reached and would otherwise print
                # misleadingly large "typical" numbers for low-station-count
                # nodes with peaky demand columns).
                _cp_mw_lat = cp_water / 1000.0
                _dT_lat = max(supply_temp_nominal_c - return_temp_c, 5.0)
                _m_typical = (25.0 / 1000.0) / (_cp_mw_lat * _dT_lat)
                logger.info(
                    f"    Node {node_id}: lateral pipe loss enabled "
                    f"(L={_lateral_length_m:.0f}m, {_n_stations_lateral} stations, "
                    f"DN{_dn_lat_mm:.0f}, extra dp@typical 25kW/station="
                    f"{_dp_lat_bar(_m_typical):.4f} bar, "
                    f"design-ceiling breakpoint={_dp_at_bp[-1]:.2f} bar)"
                )

            # Minimum differential pressure at consumer station (Ãœbergabestation):
            # P_supply - P_return >= delta_p_min_station (e.g. 0.7 bar = 70 kPa)
            # + the lateral-loss term above, if enabled for this node.
            if config.get('pressure_drop_enabled', False):
                # 2026-08-07: bounded, penalised pressure-relief SLACK. Without it,
                # a single anomalous-DATA hour makes the entire 8760 h solve
                # INFEASIBLE. Root case that motivated this (Memmingen MM-S0-HK0):
                # j_13's demand columns (V_22/23/24) are sparse daily metering --
                # V_22 has only ~21 non-NaN hours in 2025, a mid-year commissioning
                # connection -- which the loader ffills to hourly step-holds; the
                # coupled pressure system at exactly one filled hour (2025-12-15
                # 15:00) has no feasible P_supply/P_return (confirmed by direct
                # gurobipy computeIIS on the infeasible LP snapshot). A whole-year
                # DH optimisation must not die on one data-artifact hour.
                #
                # 2026-09-22 FIX (B1b, author decision): the slack was found to be
                # a MATERIAL cost-comparison artefact -- Pressure_slack_cost_EUR
                # varied by up to 0.7% of the objective and by build decision (V_TES),
                # meaning "which scenario built more TES" was partly deciding "how much
                # anomalous-hour slack gets used", and the same mechanism explained 98%
                # of the previously-reported MM heat-curve lever (MODEL_AND_DOE_CONTROL
                # SS4an/SS4ao). CALION_PRESSURE_SLACK_MODE selects the treatment
                # ('objective' default = legacy slack-in-objective everywhere, unchanged;
                # 'preprocessed' = the fix).
                #
                # 2026-09-22 CORRECTION (C1, same day): the first 'preprocessed' version
                # baked in the YEAR-MAX slack as a CONSTANT all-year widening and removed
                # the slack Var GLOBALLY (every pressure_drop_enabled node, every hour).
                # For j_13 (min_required_bar=2.0, widening 3.8686 from 3 December hours)
                # that made the constraint vacuous for all 8760 hours, not just the 3
                # anomalous ones -- and a full-year verification run under that version
                # came back genuinely LP-infeasible (root relaxation infeasible): removing
                # the safety-net slack EVERYWHERE, even at hours/nodes that never used it
                # in the reference run, is not equivalent to only reproducing the
                # reference solution, and something elsewhere in the 8760h search space
                # needed it. Fix: 'preprocessed' now only overrides the EXACT (node, hour)
                # pairs listed in pressure_relief_widening.json (from the reference run's
                # own recorded nonzero slack hours) -- there, the slack Var is forced to 0
                # (an explicit "no slack return", not silently re-enabled) and the bound is
                # widened by exactly the historical value at that hour. EVERY other hour,
                # at this node and every other node, keeps the ordinary penalised slack
                # mechanism completely unchanged -- 'preprocessed' no longer removes the
                # general safety net, it only retires it at the specific points it is
                # known (from the reference run) to have been used.
                _mode = os.environ.get('CALION_PRESSURE_SLACK_MODE', 'objective').strip().lower()
                _widen_hours: dict[int, float] = {}
                if _mode == 'preprocessed':
                    _wt = _pressure_relief_widening().get(node_id, {}).get('hours', {})
                    _widen_hours = {int(_h): float(_v) for _h, _v in _wt.items()}
                    if _widen_hours:
                        logger.info("[PRESSURE-RELIEF] %s: hard-widened at %d specific hour(s) "
                                    "(preprocessed, slack fixed to 0 there only; max %.4f bar)",
                                    node_id, len(_widen_hours), max(_widen_hours.values()))
                _slack_enabled = bool(config.get('pressure_slack', True))
                _station_slack = None
                if _slack_enabled:
                    _station_slack = pyo.Var(time_set, domain=pyo.NonNegativeReals)
                    setattr(model, f'{prefix}_station_dp_slack', _station_slack)
                    # Penalty sizing (2026-08-07): must be (a) >> the marginal
                    # value of relaxing the consumer differential (~1-10 EUR/bar
                    # of avoided pump work) so slack stays 0 at every normal hour,
                    # yet (b) << the MIPGap tolerance in absolute EUR (0.5% of a
                    # ~350k objective = ~1750 EUR) so the penalty on the tiny
                    # artifact-hour slack (~0.5 bar total) does NOT inflate the
                    # reported optimality gap or distort the LP bound. 1e3 EUR/bar
                    # -> ~500 EUR total penalty: deters abuse by 100x, stays well
                    # under the gap tolerance. (A 1e5 first cut inflated the gap
                    # to ~18% purely from incumbent-vs-bound penalty asymmetry --
                    # the LP bound uses fractional slack cheaply while the
                    # incumbent pays the full penalty; 1e3 removes that artefact.)
                    _pen = float(config.get('pressure_slack_penalty', 1e3) or 1e3)
                    if not hasattr(model, 'pressure_slack_terms'):
                        model.pressure_slack_terms = []
                    model.pressure_slack_terms.append((_station_slack, _pen))
                    if _widen_hours:
                        # "No slack return": at exactly the widened hours, the hard bound
                        # must carry the relief alone -- fix slack to 0 so it cannot help.
                        # ── D1 active-assertion (2026-09-22) ────────────────────────────────
                        # A widened hour that is NOT found in this run's time_set is silent by
                        # construction for a genuine partial-year run (e.g. a summer-only test
                        # legitimately never reaches December) -- but for a FULL-YEAR run
                        # (len(time_set) >= 8760, the horizon the widening table was itself
                        # derived from) every listed hour MUST be found; anything else means an
                        # index mismatch between the reference audit and this run, which must
                        # fail LOUDLY, not silently no-op (this is exactly how the first version
                        # of this fix produced a false-negative smoke test: a short window
                        # re-indexes model.t locally, so "not found" looked like "nothing to do"
                        # instead of "this test cannot exercise the widening at all").
                        _n_req = len(_widen_hours)
                        _n_applied = 0
                        for _th in _widen_hours:
                            if _th in _station_slack:
                                _station_slack[_th].fix(0.0)
                                _n_applied += 1
                        logger.info("[PRESSURE-RELIEF] %s: applied %d/%d widened hour(s) in this "
                                    "run's time_set (len=%d)", node_id, _n_applied, _n_req, len(time_set))
                        assert _n_applied > 0, (
                            f"[PRESSURE-RELIEF] {node_id}: 0 of {_n_req} widened hours found in "
                            f"this run's time_set -- CALION_PRESSURE_SLACK_MODE=preprocessed would "
                            f"silently do nothing for this node. Short-window test using "
                            f"CALION_HORIZON_START/END must account for the offset "
                            f"(t_abs = t_offset + t_local); this run cannot exercise the widening.")
                        if len(time_set) >= 8760 and _n_applied != _n_req:
                            raise AssertionError(
                                f"[PRESSURE-RELIEF] {node_id}: full-year run (T={len(time_set)}) but "
                                f"only {_n_applied}/{_n_req} widened hours from the reference table "
                                f"were found in this run's time_set -- index mismatch between the "
                                f"reference audit and this run, investigate before trusting results.")
                def _station_dp_rule(m, t, _ps=pressure_supply, _pr=pressure_return,
                                      _dp=delta_p_min_station, _lat=lateral_dp_extra,
                                      _sl=_station_slack, _wh=_widen_hours):
                    _extra = _lat[t] if _lat is not None else 0.0
                    _slack = _sl[t] if _sl is not None else 0.0
                    _w = _wh.get(t, 0.0)
                    return _ps[t] - _pr[t] + _slack >= (_dp - _w) + _extra
                setattr(model, f'{prefix}_station_dp',
                        pyo.Constraint(time_set, rule=_station_dp_rule))

        # ============================================================
        # CONSTRAINTS
        # ============================================================

        # (1) Enthalpy balance (temperature mixing) for nodes with incoming pipes.
        #
        # Linearised mixing law (valid for constant cp):
        #   T_supply[t] Ã— Î£_in m_dot_in[t] = Î£_in (m_dot_in[t] Ã— T_supply_out_pipe[t])
        #
        # This sets node supply temperature as the flow-weighted average of all
        # incoming pipe supply outlet temperatures.  For a single pipe the
        # constraint reduces to a simple equality (T_node = T_pipe_out).
        if incoming_pipes and _l3plus_node_var:
            # L3+ spatial temperature propagation (2026-07-08): T_supply is a real
            # Var here (see gate above), mixing incoming pipes' McCormick-relaxed
            # W_sup_out enthalpy-flux Vars -- reuses the exact same relaxation
            # utility pipe_pair.py already uses for its own W variables, no new
            # relaxation scheme.
            if len(incoming_pipes) == 1:
                pipe_id = incoming_pipes[0]
                pipe_prefix = pipe_id.upper().replace('-', '_')
                pipe_T_out = getattr(model, f'{pipe_prefix}_T_supply_out')

                def single_temp_rule_l3plus(m, t, _pt=pipe_T_out):
                    return T_supply[t] == _pt[t]

                setattr(model, f'{prefix}_temp_mixing_l3plus',
                        pyo.Constraint(time_set, rule=single_temp_rule_l3plus))
                logger.info(f"    Node {node_id}: L3+ single-pipe temperature link (exact, Var==Var)")
            else:
                # >=2 incoming pipes: proper flow-weighted enthalpy mixing via
                # McCormick relaxation. Not exercised by either live topology
                # today (both are trees with <=1 incoming pipe per node) --
                # implemented for generality but untested against real meshed
                # data; treat as forward-looking until a meshed scenario exists.
                m_dot_total = pyo.Var(time_set, domain=pyo.Reals)
                setattr(model, f'{prefix}_m_dot_supply_in_total', m_dot_total)

                def m_dot_total_rule(m, t, _pipes=incoming_pipes):
                    return m_dot_total[t] == sum(
                        getattr(m, f'{p.upper().replace("-", "_")}_m_dot')[t] for p in _pipes
                    )
                setattr(model, f'{prefix}_m_dot_supply_in_total_eq',
                        pyo.Constraint(time_set, rule=m_dot_total_rule))

                W_node_sup = pyo.Var(time_set, domain=pyo.Reals)
                setattr(model, f'{prefix}_W_node_sup', W_node_sup)

                def W_node_sup_rule(m, t, _pipes=incoming_pipes):
                    return W_node_sup[t] == sum(
                        getattr(m, f'{p.upper().replace("-", "_")}_W_sup_out')[t] for p in _pipes
                    )
                setattr(model, f'{prefix}_W_node_sup_eq',
                        pyo.Constraint(time_set, rule=W_node_sup_rule))

                _pipe_max_flows = [
                    getattr(model, f'{p.upper().replace("-", "_")}_m_dot').ub or 0.0
                    for p in incoming_pipes
                ]
                _m_dot_total_ub = sum(abs(v) for v in _pipe_max_flows) or 1.0
                _mccormick(
                    model, f'{prefix}_W_node_sup_mix', W_node_sup, m_dot_total, T_supply,
                    -_m_dot_total_ub, _m_dot_total_ub, supply_temp_min, supply_temp_max,
                    time_set, scale=cp_water,
                )
                logger.info(
                    f"    Node {node_id}: L3+ multi-pipe enthalpy mixing "
                    f"({len(incoming_pipes)} pipes, McCormick-relaxed)"
                )

        elif incoming_pipes and not milp_linearize_temp:
            if len(incoming_pipes) == 1:
                pipe_id = incoming_pipes[0]
                pipe_prefix = pipe_id.upper().replace('-', '_')

                def single_temp_rule(m, t, _pp=pipe_prefix):
                    pipe_T_out = getattr(m, f'{_pp}_T_supply_out')
                    return T_supply[t] == pipe_T_out[t]

                setattr(model, f'{prefix}_temp_mixing',
                        pyo.Constraint(time_set, rule=single_temp_rule))
                logger.info(f"    Node {node_id}: single-pipe temperature link")

            else:
                # Multi-pipe enthalpy balance: bilinear mixing (handled by QP/MIQP solver)
                def multi_temp_rule(m, t, _pipes=incoming_pipes):
                    total_m = sum(
                        getattr(m, f'{p.upper().replace("-", "_")}_m_dot')[t]
                        for p in _pipes
                    )
                    weighted_T = sum(
                        getattr(m, f'{p.upper().replace("-", "_")}_m_dot')[t] *
                        getattr(m, f'{p.upper().replace("-", "_")}_T_supply_out')[t]
                        for p in _pipes
                    )
                    return T_supply[t] * total_m == weighted_T

                setattr(model, f'{prefix}_temp_mixing',
                        pyo.Constraint(time_set, rule=multi_temp_rule))
                logger.info(
                    f"    Node {node_id}: multi-pipe enthalpy balance "
                    f"({len(incoming_pipes)} pipes, bilinear â€” needs QP solver)"
                )

        # MILP Mode: Fix T_supply to nominal (linear approximation for multi-pipe)
        # Only add constraint if T_supply is a Var (for producers); when T_supply
        # is already a Param (consumer/junction in MILP mode), it's already fixed.
        elif incoming_pipes and milp_linearize_temp and len(incoming_pipes) > 1:
            if isinstance(T_supply, pyo.Var):
                def multi_temp_milp_rule(m, t):
                    return T_supply[t] == supply_temp_nominal_c

                setattr(model, f'{prefix}_temp_mixing_milp',
                        pyo.Constraint(time_set, rule=multi_temp_milp_rule))
                logger.info(
                    f"    Node {node_id}: multi-pipe MILP mode â€” T_supply fixed to {supply_temp_nominal_c}Â°C"
                )
            else:
                logger.info(
                    f"    Node {node_id}: multi-pipe MILP mode â€” T_supply already a Param"
                )

        # (2) Mass balance: Î£ m_dot_in[t] = Î£ m_dot_out[t] + m_dot_demand[t]
        #
        # For producer nodes: incoming=[], outgoing=[...], m_dot_demand=0
        #   â†’ trivial 0 == Î£ m_dot_out (not a useful constraint; skip for producers)
        # For junction nodes: m_dot_demand=0
        #   â†’ Î£ m_dot_in == Î£ m_dot_out
        # For consumer nodes: m_dot_demand >= 0
        #   â†’ Î£ m_dot_in == Î£ m_dot_out + m_dot_demand
        #
        # Keep Kirchhoff active whenever this node participates in supply flow
        # balance. Demand-delay decoupling is handled by dedicated demand-link
        # constraints in network_manager, not by disabling mass balance here.
        if incoming_pipes or (node_type not in ('producer', 'mixed') and outgoing_pipes):
            def mass_balance_rule(m, t, _in=incoming_pipes, _out=outgoing_pipes):
                total_in = sum(
                    getattr(m, f'{p.upper().replace("-", "_")}_m_dot')[t]
                    for p in _in
                )
                total_out = sum(
                    getattr(m, f'{p.upper().replace("-", "_")}_m_dot')[t]
                    for p in _out
                )
                if node_type in ('consumer', 'mixed'):
                    demand_var = getattr(m, f'{prefix}_m_dot_demand')
                    return total_in == total_out + demand_var[t]
                return total_in == total_out

            setattr(model, f'{prefix}_mass_balance',
                    pyo.Constraint(time_set, rule=mass_balance_rule))

        # (3) Heat demand satisfaction (consumer nodes only)
        # Q_demand [MW] = m_dot [kg/s] Ã— c_p [kJ/(kgÂ·K)] Ã— (T_supply - T_return) [K] / 1000
        milp_linearize = config.get('milp_linearize', False)

        if node_type in ('consumer', 'mixed'):
            is_terminal_consumer = (len(outgoing_pipes) == 0)
            apply_tuning_on_passthrough = bool(
                config.get('return_temp_apply_on_passthrough', False)
            )
            apply_frame_on_passthrough = bool(
                config.get('return_temp_frame_on_passthrough', False)
            )
            if milp_linearize and not outgoing_pipes:
                # Terminal consumer in MILP mode: demand is enforced through
                # Q_consumer == Q_demand in the network manager.  The heat_demand
                # constraint (m_dot_demand â†” Q_demand) is skipped because transport
                # delay decouples instantaneous flow from instantaneous demand.
                logger.info(
                    f"    Node {node_id}: MILP terminal consumer â€” "
                    f"heat_demand constraint skipped (enforced via Q_consumer)"
                )
            elif milp_linearize:
                # MILP passthrough consumer: still needs m_dot_demand for mass balance.
                # BUGFIX (2026-07-07): this used to convert via a single flat
                # `dT_nominal = supply_temp_nominal_c - return_temp_c` computed
                # from the yearly-AVERAGE nominal temp, even after fix 4 gave
                # T_supply a real per-timestep heating-curve value -- so this
                # constraint alone kept using the old constant ΔT regardless,
                # while the incoming/outgoing pipes' own Q<->m_dot conversion
                # correctly used the hourly ΔT. That mismatch is exactly what
                # kept passthrough consumer nodes (e.g. Memmingen's j_3/j_5/j_9/
                # j_12/j_13) infeasible even after fix 4: confirmed via IIS at
                # J_5's January demand peak (hour 538) that m_dot_demand's
                # implied ΔT was still 27.56°C (the old yearly average) while
                # T_supply[t]-T_return[t] there is really 24.79°C. Fix: use the
                # node's own per-timestep T_supply[t]/T_return[t] directly, the
                # same Param-valued linear-coefficient pattern pipe_pair.py's
                # heat_delivered_rule_milp already uses successfully.
                _supply_is_var = isinstance(T_supply, pyo.Var)
                _return_is_var = isinstance(T_return, pyo.Var)

                if not _supply_is_var and not _return_is_var:
                    # Legacy path: both Params -- unchanged from pre-2026-07-08.
                    def heat_demand_rule_milp(m, t):
                        q_req = Q_demand[t]
                        if Q_demand_slack is not None:
                            q_req = q_req - Q_demand_slack[t]
                        dT_t = T_supply[t] - T_return[t]
                        return m_dot_demand[t] * cp_water * dT_t == q_req * 1000

                    setattr(model, f'{prefix}_heat_demand',
                            pyo.Constraint(time_set, rule=heat_demand_rule_milp))
                else:
                    # L3+ (2026-07-08) or a node whose T_return happens to be a
                    # Var independently of L3+ (e.g. stateful_v2 return model --
                    # NOT reachable for consumer/mixed nodes in either current
                    # network config, since neither sets return_temp_load_factor,
                    # but handled for robustness rather than left as a silent
                    # bilinear-term gap). Each side of m_dot_demand[t]*cp*(T_supply
                    # - T_return) is McCormick-relaxed independently of the
                    # other, mirroring pipe_pair.py's own heat_delivered_rule_milp
                    # L3+ pattern (W_demand <-> W_sup_in) and constraint_builder.py's
                    # _attach_local_generation_mdot (same per-side pattern).
                    if _supply_is_var:
                        W_demand = pyo.Var(time_set, domain=pyo.NonNegativeReals,
                                            bounds=(0, _mdot_ub * cp_water * supply_temp_max))
                        setattr(model, f'{prefix}_W_demand', W_demand)
                        _mccormick(model, f'{prefix}_W_demand_mix', W_demand, m_dot_demand, T_supply,
                                   0, _mdot_ub, supply_temp_min, supply_temp_max, time_set, scale=cp_water)
                        sup_term_at = lambda t: W_demand[t]
                    else:
                        sup_term_at = lambda t: m_dot_demand[t] * cp_water * T_supply[t]

                    if _return_is_var:
                        W_ret_demand = pyo.Var(time_set, domain=pyo.NonNegativeReals,
                                                bounds=(0, _mdot_ub * cp_water * return_temp_max))
                        setattr(model, f'{prefix}_W_ret_demand', W_ret_demand)
                        _mccormick(model, f'{prefix}_W_ret_demand_mix', W_ret_demand, m_dot_demand, T_return,
                                   0, _mdot_ub, return_temp_min, return_temp_max, time_set, scale=cp_water)
                        ret_term_at = lambda t: W_ret_demand[t]
                    else:
                        ret_term_at = lambda t: m_dot_demand[t] * cp_water * T_return[t]

                    def heat_demand_rule_l3plus(m, t, _sup=sup_term_at, _ret=ret_term_at):
                        q_req = Q_demand[t]
                        if Q_demand_slack is not None:
                            q_req = q_req - Q_demand_slack[t]
                        return _sup(t) - _ret(t) == q_req * 1000

                    setattr(model, f'{prefix}_heat_demand',
                            pyo.Constraint(time_set, rule=heat_demand_rule_l3plus))
            else:
                # Full nonlinear mode (bilinear â€” requires QP/NLP solver)
                # Use cp/1000 to keep coefficients O(1) in MW units â€” avoids
                # a Ã—1000 factor in Gurobi's QLMatrix that causes BQP/RLT cuts
                # to be numerically unreliable (false infeasibility).
                cp_mw = cp_water / 1000  # MWÂ·s/(kgÂ·K)

                def heat_demand_rule(m, t):
                    if Q_demand_slack is not None:
                        return Q_demand[t] - Q_demand_slack[t] == (
                            m_dot_demand[t] * cp_mw * (T_supply[t] - T_return[t])
                        )
                    return Q_demand[t] == m_dot_demand[t] * cp_mw * (T_supply[t] - T_return[t])

                setattr(model, f'{prefix}_heat_demand',
                        pyo.Constraint(time_set, rule=heat_demand_rule))

            # (3a) Optional hard minimum temperature spread T_supply - T_return >= min_dT
            # Only meaningful in NLP mode where both are Vars. Default 0 = disabled.
            min_dT_c = float(config.get('min_delta_T_c', 0.0))
            if min_dT_c > 0 and not milp_linearize:
                setattr(model, f'{prefix}_min_dT',
                        pyo.Constraint(time_set,
                                       rule=lambda m, t: T_supply[t] - T_return[t] >= min_dT_c))
                logger.info("    Node %s: min ΔT = %.1f°C enforced", node_id, min_dT_c)

            # (3b) Optional load-dependent return temperature
            def _register_return_anchor_penalty(slack_var, weight_eur_per_c):
                if weight_eur_per_c <= 0.0:
                    return
                if not hasattr(model, 'return_temp_anchor_penalty_terms'):
                    model.return_temp_anchor_penalty_terms = []
                model.return_temp_anchor_penalty_terms.append((slack_var, float(weight_eur_per_c)))

            if stateful_return_v2 and isinstance(T_return, pyo.Var):
                rv2_params = config.get('return_v2_params', {})
                if not isinstance(rv2_params, dict):
                    rv2_params = {}
                a0 = float(rv2_params.get('a0', return_temp_c))
                a_q = float(rv2_params.get('a_q', 0.5))
                a_out = float(rv2_params.get('a_out', 0.0))
                a_sup = float(rv2_params.get('a_sup', 0.05))
                alpha = float(rv2_params.get('alpha', 0.35))
                q_ref = float(rv2_params.get('q_ref', 0.0))
                t_outdoor_ref = float(rv2_params.get('t_outdoor_ref', 10.0))
                t_supply_ref = float(rv2_params.get('t_supply_ref', supply_temp_nominal_c))
                state_init_c = float(config.get('return_state_init_c', 56.9) or 56.9)
                allow_negative_a_q = bool(config.get('return_v2_allow_negative_a_q', False))
                if allow_negative_a_q:
                    a_q = float(max(-8.0, min(8.0, a_q)))
                else:
                    a_q = float(max(0.2, min(8.0, a_q)))
                a_out = float(max(-0.4, min(0.4, a_out)))
                a_sup = float(max(0.0, min(0.5, a_sup)))
                alpha = float(max(0.15, min(0.85, alpha)))
                state_init_c = float(max(30.0, min(80.0, state_init_c)))

                outdoor_profile = config.get('return_v2_outdoor_profile', {})
                if not isinstance(outdoor_profile, dict):
                    outdoor_profile = {}

                setattr(
                    model,
                    f'{prefix}_T_return_state',
                    pyo.Var(time_set, domain=pyo.NonNegativeReals, bounds=(30.0, 80.0)),
                )
                setattr(
                    model,
                    f'{prefix}_return_state_slack_pos',
                    pyo.Var(time_set, domain=pyo.NonNegativeReals),
                )
                setattr(
                    model,
                    f'{prefix}_return_state_slack_neg',
                    pyo.Var(time_set, domain=pyo.NonNegativeReals),
                )
                setattr(
                    model,
                    f'{prefix}_return_link_slack_pos',
                    pyo.Var(time_set, domain=pyo.NonNegativeReals),
                )
                setattr(
                    model,
                    f'{prefix}_return_link_slack_neg',
                    pyo.Var(time_set, domain=pyo.NonNegativeReals),
                )
                T_return_state = getattr(model, f'{prefix}_T_return_state')
                s_dyn_pos = getattr(model, f'{prefix}_return_state_slack_pos')
                s_dyn_neg = getattr(model, f'{prefix}_return_state_slack_neg')
                s_link_pos = getattr(model, f'{prefix}_return_link_slack_pos')
                s_link_neg = getattr(model, f'{prefix}_return_link_slack_neg')

                def _target_temp_expr(t):
                    t_outdoor = float(
                        outdoor_profile.get(
                            t,
                            outdoor_profile.get(str(t), t_outdoor_ref),
                        )
                    )
                    return (
                        a0
                        + a_q * (Q_demand[t] - q_ref)
                        + a_out * (t_outdoor_ref - t_outdoor)
                        + a_sup * (T_supply[t] - t_supply_ref)
                    )

                t_list = list(time_set)
                if t_list:
                    t0 = t_list[0]

                    setattr(
                        model,
                        f'{prefix}_return_state_init',
                        pyo.Constraint(
                            expr=T_return_state[t0] == state_init_c + s_dyn_pos[t0] - s_dyn_neg[t0]
                        ),
                    )

                    if len(t_list) > 1:
                        setattr(model, f'{prefix}_return_state_idx', pyo.RangeSet(1, len(t_list) - 1))
                        state_idx = getattr(model, f'{prefix}_return_state_idx')

                        def _state_dyn_rule(m, k):
                            t_prev = t_list[k - 1]
                            t_now = t_list[k]
                            return (
                                T_return_state[t_now]
                                == (1.0 - alpha) * T_return_state[t_prev]
                                + alpha * _target_temp_expr(t_now)
                                + s_dyn_pos[t_now]
                                - s_dyn_neg[t_now]
                            )

                        setattr(
                            model,
                            f'{prefix}_return_state_dyn',
                            pyo.Constraint(state_idx, rule=_state_dyn_rule),
                        )

                    setattr(
                        model,
                        f'{prefix}_return_state_link',
                        pyo.Constraint(
                            time_set,
                            rule=lambda m, t: T_return[t] == T_return_state[t] + s_link_pos[t] - s_link_neg[t],
                        ),
                    )

                _register_return_anchor_penalty(s_dyn_pos, return_state_penalty)
                _register_return_anchor_penalty(s_dyn_neg, return_state_penalty)
                _register_return_anchor_penalty(s_link_pos, return_link_penalty)
                _register_return_anchor_penalty(s_link_neg, return_link_penalty)

                flow_anchor_profile = config.get('flow_anchor_profile_kg_s', {})
                if (
                    isinstance(flow_anchor_profile, dict)
                    and flow_anchor_profile
                    and isinstance(m_dot_demand, pyo.Var)
                    and flow_anchor_penalty > 0.0
                ):
                    setattr(
                        model,
                        f'{prefix}_flow_anchor_slack_pos',
                        pyo.Var(time_set, domain=pyo.NonNegativeReals),
                    )
                    setattr(
                        model,
                        f'{prefix}_flow_anchor_slack_neg',
                        pyo.Var(time_set, domain=pyo.NonNegativeReals),
                    )
                    flow_slack_pos = getattr(model, f'{prefix}_flow_anchor_slack_pos')
                    flow_slack_neg = getattr(model, f'{prefix}_flow_anchor_slack_neg')

                    def _flow_ref(t):
                        raw = flow_anchor_profile.get(t, flow_anchor_profile.get(str(t), None))
                        if raw is None:
                            return None
                        try:
                            return max(0.0, float(raw))
                        except Exception:
                            return None

                    def _flow_anchor_lb_rule(m, t):
                        ref = _flow_ref(t)
                        if ref is None:
                            return pyo.Constraint.Skip
                        return m_dot_demand[t] >= ref - flow_slack_neg[t]

                    def _flow_anchor_ub_rule(m, t):
                        ref = _flow_ref(t)
                        if ref is None:
                            return pyo.Constraint.Skip
                        return m_dot_demand[t] <= ref + flow_slack_pos[t]

                    setattr(
                        model,
                        f'{prefix}_flow_anchor_lb',
                        pyo.Constraint(time_set, rule=_flow_anchor_lb_rule),
                    )
                    setattr(
                        model,
                        f'{prefix}_flow_anchor_ub',
                        pyo.Constraint(time_set, rule=_flow_anchor_ub_rule),
                    )
                    _register_return_anchor_penalty(flow_slack_pos, flow_anchor_penalty)
                    _register_return_anchor_penalty(flow_slack_neg, flow_anchor_penalty)

                # Prevent legacy return-load constraints from being generated in v2 mode.
                return_temp_load_factor = 0.0
                return_temp_ref_profile = None
                return_temp_band_profile = None
                return_temp_max_step_c = 0.0

            load_dep_active = False
            load_dep_half_swing_c = 0.0
            return_temp_load_mode = str(
                config.get('return_temp_load_mode', 'equal')
            ).strip().lower()
            if return_temp_load_mode not in ('equal', 'upper', 'band'):
                return_temp_load_mode = 'equal'
            load_relax_c = float(config.get('return_temp_load_relax_c', 0.0) or 0.0)
            load_relax_c = max(0.0, load_relax_c)
            if (
                isinstance(T_return, pyo.Var)
                and (is_terminal_consumer or apply_tuning_on_passthrough)
                and return_temp_range is not None
                and return_temp_load_factor > 0
            ):
                T_ret_min_v, T_ret_max_v = return_temp_range
                T_ret_base = (T_ret_min_v + T_ret_max_v) / 2
                delta_T_range = T_ret_max_v - T_ret_min_v

                peak_demand_mw = config.get('peak_demand_mw', None)
                if peak_demand_mw is None and hasattr(model, 'heatd'):
                    demand_frac = config.get('demand_fraction', 0.0)
                    peak_demand_mw = max(pyo.value(model.heatd[t]) for t in time_set) * demand_frac

                if peak_demand_mw and peak_demand_mw > 0:
                    # Guard very small node peaks to avoid extreme return-temperature
                    # slopes (k) on low-demand nodes during calibration windows.
                    peak_floor_mw = float(config.get('return_temp_peak_floor_mw', 0.75) or 0.75)
                    peak_floor_mw = max(0.05, peak_floor_mw)
                    peak_eff_mw = max(float(peak_demand_mw), peak_floor_mw)
                    k_ret_temp = return_temp_load_factor * delta_T_range / peak_eff_mw
                    load_dep_half_swing_c = abs(k_ret_temp) * 0.5 * peak_demand_mw
                    load_dep_active = True

                    has_ref_profile = (
                        isinstance(return_temp_ref_profile, dict)
                        and bool(return_temp_ref_profile)
                    )

                    def _target_temp(t):
                        if has_ref_profile:
                            _t_ref = float(
                                return_temp_ref_profile.get(
                                    t,
                                    return_temp_ref_profile.get(str(t), T_ret_base),
                                )
                            )
                        else:
                            _t_ref = T_ret_base
                        _t_ref = _t_ref + return_temp_ref_shift_c
                        return _t_ref + k_ret_temp * (
                            Q_demand[t] - 0.5 * peak_demand_mw
                        )

                    if return_temp_soft_anchor_enabled:
                        if return_temp_load_mode == 'upper':
                            setattr(
                                model,
                                f'{prefix}_return_temp_load_slack_ub',
                                pyo.Var(time_set, domain=pyo.NonNegativeReals),
                            )
                            load_slack_ub = getattr(model, f'{prefix}_return_temp_load_slack_ub')

                            def return_temp_load_ub_rule(m, t, _sl=load_slack_ub):
                                return T_return[t] <= _target_temp(t) + _sl[t]

                            setattr(
                                model,
                                f'{prefix}_return_temp_load_ub',
                                pyo.Constraint(time_set, rule=return_temp_load_ub_rule),
                            )
                            _register_return_anchor_penalty(
                                load_slack_ub, return_temp_soft_anchor_weight_load
                            )
                        else:
                            relax_band = load_relax_c if return_temp_load_mode == 'band' else 0.0
                            setattr(
                                model,
                                f'{prefix}_return_temp_load_slack_lb',
                                pyo.Var(time_set, domain=pyo.NonNegativeReals),
                            )
                            setattr(
                                model,
                                f'{prefix}_return_temp_load_slack_ub',
                                pyo.Var(time_set, domain=pyo.NonNegativeReals),
                            )
                            load_slack_lb = getattr(model, f'{prefix}_return_temp_load_slack_lb')
                            load_slack_ub = getattr(model, f'{prefix}_return_temp_load_slack_ub')

                            def return_temp_load_lb_rule(m, t, _sl=load_slack_lb, _rel=relax_band):
                                return T_return[t] >= _target_temp(t) - _rel - _sl[t]

                            def return_temp_load_ub_rule(m, t, _sl=load_slack_ub, _rel=relax_band):
                                return T_return[t] <= _target_temp(t) + _rel + _sl[t]

                            setattr(
                                model,
                                f'{prefix}_return_temp_load_lb',
                                pyo.Constraint(time_set, rule=return_temp_load_lb_rule),
                            )
                            setattr(
                                model,
                                f'{prefix}_return_temp_load_ub',
                                pyo.Constraint(time_set, rule=return_temp_load_ub_rule),
                            )
                            _register_return_anchor_penalty(
                                load_slack_lb, return_temp_soft_anchor_weight_load
                            )
                            _register_return_anchor_penalty(
                                load_slack_ub, return_temp_soft_anchor_weight_load
                            )
                    else:
                        if return_temp_load_mode == 'equal':
                            def return_temp_load_rule(m, t):
                                return T_return[t] == _target_temp(t)
                            setattr(model, f'{prefix}_return_temp_load',
                                    pyo.Constraint(time_set, rule=return_temp_load_rule))
                        elif return_temp_load_mode == 'upper':
                            def return_temp_load_ub_rule(m, t):
                                return T_return[t] <= _target_temp(t)
                            setattr(model, f'{prefix}_return_temp_load_ub',
                                    pyo.Constraint(time_set, rule=return_temp_load_ub_rule))
                        else:  # band
                            def return_temp_load_lb_rule(m, t, _rel=load_relax_c):
                                return T_return[t] >= _target_temp(t) - _rel
                            def return_temp_load_ub_rule(m, t, _rel=load_relax_c):
                                return T_return[t] <= _target_temp(t) + _rel
                            setattr(model, f'{prefix}_return_temp_load_lb',
                                    pyo.Constraint(time_set, rule=return_temp_load_lb_rule))
                            setattr(model, f'{prefix}_return_temp_load_ub',
                                    pyo.Constraint(time_set, rule=return_temp_load_ub_rule))

                    logger.info(
                        f"    Node {node_id}: load-dependent T_return constraint "
                        f"(mode={return_temp_load_mode}, k={k_ret_temp:.4f} Â°C/MW, "
                        f"Q_max={peak_demand_mw:.2f} MW)"
                    )

            # (3c) Optional dynamic return-temperature frame around a reference profile.
            # Keeps T_return variable but within a physically plausible corridor.
            if (
                isinstance(T_return, pyo.Var)
                and (is_terminal_consumer or apply_frame_on_passthrough)
                and isinstance(return_temp_ref_profile, dict)
                and return_temp_ref_profile
            ):
                # If load-dependent return temperature is active, ensure the frame
                # can contain the induced swing around the reference trajectory.
                auto_band_floor_c = (
                    load_dep_half_swing_c + 0.25 if load_dep_active else 0.0
                )

                def _ref_temp(t):
                    return float(
                        return_temp_ref_profile.get(
                            t,
                            return_temp_ref_profile.get(str(t), return_temp_c),
                        )
                    )

                def _band_temp(t):
                    if isinstance(return_temp_band_profile, dict) and return_temp_band_profile:
                        if t in return_temp_band_profile:
                            return max(
                                auto_band_floor_c,
                                max(0.0, float(return_temp_band_profile[t])),
                            )
                        if str(t) in return_temp_band_profile:
                            return max(
                                auto_band_floor_c,
                                max(0.0, float(return_temp_band_profile[str(t)])),
                            )
                    return max(auto_band_floor_c, max(0.0, return_temp_band_c))

                def _ret_frame_lb_rule(m, t):
                    return T_return[t] >= _ref_temp(t) - _band_temp(t)

                def _ret_frame_ub_rule(m, t):
                    return T_return[t] <= _ref_temp(t) + _band_temp(t)

                if return_temp_soft_anchor_enabled:
                    setattr(
                        model,
                        f'{prefix}_return_frame_slack_lb',
                        pyo.Var(time_set, domain=pyo.NonNegativeReals),
                    )
                    setattr(
                        model,
                        f'{prefix}_return_frame_slack_ub',
                        pyo.Var(time_set, domain=pyo.NonNegativeReals),
                    )
                    frame_slack_lb = getattr(model, f'{prefix}_return_frame_slack_lb')
                    frame_slack_ub = getattr(model, f'{prefix}_return_frame_slack_ub')

                    def _ret_frame_lb_soft_rule(m, t, _sl=frame_slack_lb):
                        return T_return[t] >= _ref_temp(t) - _band_temp(t) - _sl[t]

                    def _ret_frame_ub_soft_rule(m, t, _sl=frame_slack_ub):
                        return T_return[t] <= _ref_temp(t) + _band_temp(t) + _sl[t]

                    setattr(
                        model,
                        f'{prefix}_return_frame_lb',
                        pyo.Constraint(time_set, rule=_ret_frame_lb_soft_rule),
                    )
                    setattr(
                        model,
                        f'{prefix}_return_frame_ub',
                        pyo.Constraint(time_set, rule=_ret_frame_ub_soft_rule),
                    )
                    _register_return_anchor_penalty(
                        frame_slack_lb, return_temp_soft_anchor_weight_frame
                    )
                    _register_return_anchor_penalty(
                        frame_slack_ub, return_temp_soft_anchor_weight_frame
                    )
                else:
                    setattr(model, f'{prefix}_return_frame_lb',
                            pyo.Constraint(time_set, rule=_ret_frame_lb_rule))
                    setattr(model, f'{prefix}_return_frame_ub',
                            pyo.Constraint(time_set, rule=_ret_frame_ub_rule))
                if auto_band_floor_c > 0.0:
                    logger.info(
                        f"    Node {node_id}: dynamic T_return frame activated "
                        f"(auto band floor {auto_band_floor_c:.2f}Â°C)"
                    )
                else:
                    logger.info(f"    Node {node_id}: dynamic T_return frame activated")

            # (3d) Optional anti-oscillation guard for low-demand nodes:
            # bound timestep-to-timestep return-temperature jumps.
            if isinstance(T_return, pyo.Var) and return_temp_max_step_c > 0:
                t_list = list(time_set)
                if len(t_list) > 1:
                    step_set_name = f'{prefix}_ret_step_idx'
                    setattr(model, step_set_name, pyo.RangeSet(1, len(t_list) - 1))
                    step_idx_set = getattr(model, step_set_name)

                    def _ret_step_up_rule(m, k):
                        t_prev = t_list[k - 1]
                        t_now = t_list[k]
                        return T_return[t_now] - T_return[t_prev] <= return_temp_max_step_c

                    def _ret_step_dn_rule(m, k):
                        t_prev = t_list[k - 1]
                        t_now = t_list[k]
                        return T_return[t_prev] - T_return[t_now] <= return_temp_max_step_c

                    setattr(
                        model,
                        f'{prefix}_return_step_up',
                        pyo.Constraint(step_idx_set, rule=_ret_step_up_rule),
                    )
                    setattr(
                        model,
                        f'{prefix}_return_step_dn',
                        pyo.Constraint(step_idx_set, rule=_ret_step_dn_rule),
                    )
                    logger.info(
                        f"    Node {node_id}: T_return anti-oscillation guard "
                        f"(max step {return_temp_max_step_c:.2f}Ã‚Â°C per timestep)"
                    )

        # ============================================================
        # PHASE 1: STATE CONSTRAINTS
        # ============================================================
        # Enforce physical validity of network states (temperatures, pressures)
        logger.info(f"  Attaching Phase 1 state constraints for node {node_id}")

        # 1. Supply >= Return temperature (prevent unphysical reversals)
        if isinstance(T_supply, pyo.Var):
            enforce_supply_ge_return_temperature(
                model, time_set, prefix, T_supply, T_return,
                node_id, config
            )

        # 2. Minimum pressure bound (cavitation + pump protection)
        enforce_minimum_pressure(
            model, time_set, prefix, pressure_supply, pressure_return,
            node_id, config
        )

        # ============================================================
        # RETURN REFERENCES
        # ============================================================

        result = {
            'id': node_id,
            'type': node_type,
            'return_model_mode': return_model_mode,
            'T_supply': T_supply,
            'T_return': T_return,
            'pressure_supply': pressure_supply,
            'pressure_return': pressure_return,
            'incoming_pipes': incoming_pipes,
            'outgoing_pipes': outgoing_pipes,
            # Direction semantics:
            # - supply incoming at node: pipes with to_node == node
            # - return incoming at node: pipes with from_node == node
            'supply_incoming_pipes': list(incoming_pipes),
            'supply_outgoing_pipes': list(outgoing_pipes),
            'return_incoming_pipes': list(outgoing_pipes),
            'return_outgoing_pipes': list(incoming_pipes),
            'return_temperature_role': 'temperature_at_node_of_incoming_return_streams',
            'pressure_coupling_owner': 'network_manager',
            'interface': {
                'temperature_coupling_owner': 'network_manager',
                'pressure_coupling_owner': 'network_manager',
                'supply_incoming_pipes': list(incoming_pipes),
                'supply_outgoing_pipes': list(outgoing_pipes),
                'return_incoming_pipes': list(outgoing_pipes),
                'return_outgoing_pipes': list(incoming_pipes),
            },
        }

        if hasattr(model, f'{prefix}_T_return_state'):
            result['T_return_state'] = getattr(model, f'{prefix}_T_return_state')

        if node_type in ('consumer', 'mixed'):
            result['Q_demand'] = Q_demand  # Param for single- and multi-consumer nodes
            result['m_dot_demand'] = m_dot_demand
            result['Q_demand_slack'] = Q_demand_slack
            result['demand_fraction'] = config.get('demand_fraction', 0.0)
            result['lateral_P_pump'] = lateral_P_pump

        if node_type in ('producer', 'mixed'):
            result['components'] = config.get('components', {})
            if not incoming_pipes:
                result['requires_supply_temp_from'] = 'profile_or_generator'

        return result

    @staticmethod
    def get_results(model, time_set, config: dict[str, Any]) -> dict[str, Any]:
        """Extract results from solved model."""
        node_id = config.get('id') or config.get('node_id')
        prefix = node_id.upper().replace('-', '_')
        node_type = config['type']
        # Normalise alias
        if node_type == 'plant':
            node_type = 'producer'

        T_supply = getattr(model, f'{prefix}_T_supply')
        T_return = getattr(model, f'{prefix}_T_return')
        T_return_state = getattr(model, f'{prefix}_T_return_state', None)

        def safe_value(var, t, default=None):
            """Safely get value, return default if uninitialized."""
            try:
                val = pyo.value(var[t])
                return val if val is not None else default
            except (ValueError, TypeError):
                return default

        if isinstance(T_supply, pyo.Var):
            t_supply_series = [safe_value(T_supply, t, 90.0) for t in time_set]
        else:
            t_supply_series = [pyo.value(T_supply[t]) for t in time_set]

        if isinstance(T_return, pyo.Var):
            t_return_series = [safe_value(T_return, t, 50.0) for t in time_set]
        else:
            t_return_series = [pyo.value(T_return[t]) for t in time_set]

        result = {
            'node_id': node_id,
            'type': node_type,
            'T_supply_c': t_supply_series,
            'T_return_c': t_return_series,
            'avg_supply_temp_c': sum(t_supply_series) / len(t_supply_series),
            'avg_return_temp_c': sum(t_return_series) / len(t_return_series),
        }

        if isinstance(T_return_state, pyo.Var):
            result['T_return_state_c'] = [safe_value(T_return_state, t, 50.0) for t in time_set]

        if node_type in ('consumer', 'mixed'):
            Q_demand = getattr(model, f'{prefix}_Q_demand')
            m_dot_demand = getattr(model, f'{prefix}_m_dot_demand')

            q_demand_series = [pyo.value(Q_demand[t]) for t in time_set]
            m_dot_series = [safe_value(m_dot_demand, t, 0.0) for t in time_set]

            dt_h = getattr(model, 'dt_h', 1.0)
            total_demand_mwh = sum(q_demand_series) * dt_h

            result.update({
                'Q_demand_mw': q_demand_series,
                'm_dot_demand_kg_s': m_dot_series,
                'total_demand_mwh': total_demand_mwh,
                'avg_demand_mw': sum(q_demand_series) / len(q_demand_series),
                'peak_demand_mw': max(q_demand_series),
            })

        return result


def _v12_mdot_ub(prefix: str, value: float) -> float:
    """Consumer-node flow ceiling, optionally taken from the full-year model (v12 Weg AB, 2026-11-12, author).

    The ceiling is 1.5 x the peak demand of the MODEL HORIZON. It bounds m_dot_demand AND places the breakpoints of
    the service-lateral PWL (lateral_w / lateral_dp_extra / P_pump_lateral). A month block therefore has other
    breakpoints than the full year, and its lateral weights are not a valid point of the full-year model (C2
    2026-11-12: 230,605 violated lateral constraints in the stitched start). CALION_MDOT_UB_EXPORT=<json> records
    the ceiling per node prefix (full-year build); CALION_MDOT_UB_REF=<json> makes a block use those values.
    Without either variable nothing changes."""
    import json as _json_mu
    import os as _os_mu
    from pathlib import Path as _Path_mu
    _ref = _os_mu.environ.get("CALION_MDOT_UB_REF")
    if _ref:
        _d = _json_mu.loads(_Path_mu(_ref).read_text(encoding="utf-8"))
        if prefix in _d:
            logger.info("[v12 AB] %s: m_dot_demand ceiling %.6f -> %.6f kg/s (full-year, CALION_MDOT_UB_REF)",
                        prefix, value, float(_d[prefix]))
            value = float(_d[prefix])
        else:
            raise KeyError(f"CALION_MDOT_UB_REF {_ref}: no ceiling for node {prefix}")
    _exp = _os_mu.environ.get("CALION_MDOT_UB_EXPORT")
    if _exp:
        _p = _Path_mu(_exp)
        _d = _json_mu.loads(_p.read_text(encoding="utf-8")) if _p.exists() else {}
        _d[prefix] = value
        _p.parent.mkdir(parents=True, exist_ok=True)
        _p.write_text(_json_mu.dumps(_d, indent=1), encoding="utf-8")
    return value
