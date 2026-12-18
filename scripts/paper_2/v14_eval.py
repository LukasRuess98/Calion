"""v14 Teil C evaluation (author order 2026-12-10, NO SOLVER): storage value, interaction I_S, HK2-RL table and old-versus-new.

Reads docs/paper_2/agent_reports/v14/runs_v14.csv (v14 solves only; v14 stands alone, it does NOT overlay v12/v13) and the runs' own
result files. The v13 numbers for the old-versus-new comparison come from runs_v12.csv + runs_v13.csv and the committed v13 tables.
Writes into docs/paper_2/agent_reports/v14/tables/:

  endtabelle.md / .csv           E1 variant (ii) leads, the point estimate WITHOUT cycling penalty is an own column, the storage value is split
                                 into operation B / tank A_tank / connection A_conn, break-even tank price; E2 variant (i) as run; E3 key figures;
                                 E4 interaction I_S at hub and source (HK0, HK2, HK2RL35 where solved); E5 hub against source at equal connection
  t2_interaction_IS.csv          E4 as csv
  hk2rl.md / .csv                HK2-RL: TAC against HK0 / HK2, AVA heat, hours with a full feed line, SCOP, storage value where solved
  alt_gegen_neu.md / .csv        v13 against v14 per comparable point (effect of data fix and model fix as far as the points isolate it)
  abgleich_kostenzeilen.csv      reconciliation of A_tank + A_conn with the measured investment rows (must be < 1 EUR)

Rules carried over from the orders: every point with a heat pump carries `wrg_unit_unconfirmed` (yes | no_hp | confirmed); "confirmed" since the author
confirmed the unit of WRG1Q_MW (2026-12-18, WRG_UNIT_CONFIRMED.txt); Memmingen is locked (not evaluated); points not solved yet appear as "ausstehend" with their block label
(B3 = SB-HK0-WP8-T146-source, B5 = SB-HK2RL35-WP8-T146-hub, B7 = SB-HK2RL35-WP0-T146-hub) and are filled in by re-running this script.

v14 specifics: the storage connection is a FIXED input of 50 MW for every storage point (A5, no -cap variants), the tank is charged with the
degressive curve in the objective of every v14 run. Variant (i) = as run (50 MW), variant (ii) = connection priced at the really used peak
max(Qc + Qd) (leading). Variant (iii) (dT-scaled line limit) does not apply: no v14 run may use more than 50 MW.

usage: python scripts/paper_2/v14_eval.py        (tests: tests/v12/test_v14_eval.py)
"""
from __future__ import annotations

import csv
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v12_eval as ev  # noqa: E402
import v13_decomp as dc  # noqa: E402
import v13_eval as v13  # noqa: E402
from v12_eval import Iv, iv_k, k  # noqa: E402

ROOT = ev.ROOT
V14_DIR = ROOT / "docs" / "paper_2" / "agent_reports" / "v14"
CSV14 = V14_DIR / "runs_v14.csv"
OUT = V14_DIR / "tables"
V13_TABLES = ROOT / "docs" / "paper_2" / "agent_reports" / "v13" / "tables"
WRG_CONFIRMED = V14_DIR / "WRG_UNIT_CONFIRMED.txt"
# flag text of the heat-pump points in the table headers; follows the confirmation file (author answer 2026-12-18)
WRG_FLAG_HP = "confirmed" if WRG_CONFIRMED.exists() else "yes"
WRG_FLAG_TXT = ("Einheit MW von Lukas am 2026-12-18 bestätigt, Entscheidung des Autors, kein Dokumentbeleg; siehe WRG_UNIT_CONFIRMED.txt"
                if WRG_CONFIRMED.exists() else "Einheit von WRG1Q_MW nicht bestätigt")
NET = "SB"
HPW = 8                 # heat-pump size [MW] of the HP points (SB 8; v15_eval sets Memmingen 1)
E_TES = 146             # tank energy [MWh] of the storage points (SB 146; Memmingen 14)
SITES = ("hub", "source")
LEVELS = ("HK0", "HK2", "HK2RL40", "HK2RL35")
LEVEL_LABEL = {"HK0": "HK0 (Messung)", "HK2": "HK2 (RL 45)", "HK2RL40": "HK2-RL40", "HK2RL35": "HK2-RL35"}
# planned storage points of v14: (HK, site, WP). WP0 at the source is the analytic corner (the tank cannot be charged without a heat pump).
PLANNED = [(hk, s, w) for hk in ("HK0", "HK2") for s in SITES for w in (0, 8)] + [("HK2RL35", "hub", 0), ("HK2RL35", "hub", 8)]
BLOCK = {"SB-HK0-WP8-T146-source": "B3", "SB-HK2RL35-WP8-T146-hub": "B5", "SB-HK2RL35-WP0-T146-hub": "B7"}
FIX_CLASS = {   # which v14 changes act on a point (what the point isolates); A1 data, A2/A3 model (heat pump), A5 connection
    (0, False): "nur Datenfix (A1)",
    (8, False): "Datenfix (A1) + Modellfix Wärmepumpe (A2 Quellgrenze, A3 COP-Senkeneintritt)",
    (0, True): "Datenfix (A1) + einheitlicher Anschluss 50 MW (A5)",
    (8, True): "Datenfix (A1) + Modellfix (A2, A3) + Anschluss 50 MW (A5)",
}


# ───────────────────────────── helpers ─────────────────────────────
def is_degressive(r: dict | None) -> bool:
    """v13 and v14 runs charge the degressive tank in their objective (v12 runs the legacy curve)."""
    s = str((r or {}).get("source_dir", "")).replace("\\", "/")
    return s.startswith("output/v13/") or s.startswith("output/v14/")


ev.is_v13_run = is_degressive      # value/tank pricing of v12_eval reads this module-level hook


def load_v14() -> dict[str, dict]:
    """The standard points of the network NET only: runs_v14.csv also carries the Memmingen points (v15) and the SB variants of v15
    (`-mask`, `-100MW`), which are evaluated on their own (v15_eval.py) and must not enter the v14 tables."""
    std = re.compile(rf"^{NET}-[A-Z0-9]+-WP\d+-T\d+-(none|hub|source)$")
    with open(CSV14, newline="", encoding="utf-8") as fh:
        return {r["scenario_id"]: r for r in csv.DictReader(fh) if std.match(r["scenario_id"])}


def pid(hk: str, wp: int, site: str | None = None) -> str:
    return ev.pid(NET, hk, wp, E_TES if site else 0, site or "none")


def wrg_flag(runs: dict, rid: str, wp: int) -> str:
    """The flag of the run row; for a point not solved yet the same rule as runs_log.wrg_unit_flag."""
    if rid in runs and runs[rid].get("wrg_unit_unconfirmed"):
        return runs[rid]["wrg_unit_unconfirmed"]
    return "no_hp" if not wp else ("confirmed" if WRG_CONFIRMED.exists() else "yes")


def f_(x) -> float:
    return ev._f(x)


def m(x, d: int = 1) -> str:
    return v13.m(x, d)


def iv_m(iv: Iv | None) -> str:
    return "–" if iv is None else f"[{iv.lo / 1e6:,.3f}; {iv.hi / 1e6:,.3f}]"


def iv_d(lo, hi, d: int = 0) -> str:
    return "–" if lo is None or hi is None or (isinstance(lo, float) and math.isnan(lo)) else f"[{lo:,.{d}f}; {hi:,.{d}f}]"


def diff_iv(a: Iv, b: Iv) -> Iv:
    """a - b of two independent certified intervals."""
    return Iv(a.lo - b.hi, a.hi - b.lo)


def balance_gate(runs: dict) -> list[str]:
    return [i for i, r in runs.items() if r.get("balance_status") != "ok"]


def pending_label(ids: list[str]) -> str:
    return ", ".join(f"{BLOCK[i]} ({i})" if i in BLOCK else i for i in ids)


# ───────────────────────────── one storage point ─────────────────────────────
def _annuity_run(parts: dict, info: dict, bound: float) -> tuple[float, float]:
    return ev.annuities("i", parts, info["pcx"], 0.0, bound)


def point_tac(runs: dict, hk: str, wp: int, site: str | None = None) -> ev.Tac | None:
    """TAC of a point; WP0 with the tank at the source is the analytic corner (needs the paired WP8 source point); None if not solved."""
    if site == "source" and wp == 0:
        ref, pair = runs.get(pid(hk, 0)), runs.get(pid(hk, HPW, "source"))
        if not ref or not pair:
            return None
        info = ev.tes_info(pair)
        ep = ev.econ_params(NET, info["key"])
        parts = ev.tes_parts(info, ep, "degressive")
        pb = ev.p_bounds(info["p2e"], info["E"], ep["power_max_mw"], info["dT"])
        return ev.analytic_corner(ev.tac_of(ref), sum(_annuity_run(parts, info, min(pb["bound"], info["P"]))))
    r = runs.get(pid(hk, wp, site))
    return ev.tac_of(r) if r else None


def storage_row(runs: dict, hk: str, site: str, wp: int) -> dict:
    tes_id, ref_id = pid(hk, wp, site), pid(hk, wp)
    corner = site == "source" and wp == 0
    paired = pid(hk, HPW, "source") if corner else tes_id
    need = [ref_id, paired]
    base = {"HK": hk, "site": site, "WP_MW": wp, "id": tes_id, "ref_id": ref_id, "wrg_unit_unconfirmed": wrg_flag(runs, tes_id, wp),
            "corner": corner}
    missing = [i for i in need if i not in runs]
    if missing:
        return {**base, "status": "ausstehend", "missing": missing, "pending": pending_label([tes_id] if tes_id in missing else missing)}
    rt = runs[paired]
    info = ev.tes_info(rt)
    ep = ev.econ_params(NET, info["key"])
    parts = ev.tes_parts(info, ep, "degressive" if is_degressive(rt) else "legacy")
    pb = ev.p_bounds(info["p2e"], info["E"], ep["power_max_mw"], info["dT"])
    bound = min(pb["bound"], info["P"])                              # a run cannot use more than its fixed connection
    ps = ev.power_stats(info["qc"], info["qd"], bound)
    t_ref = ev.tac_of(runs[ref_id])
    ann_run = _annuity_run(parts, info, bound)
    t_a = ev.analytic_corner(t_ref, sum(ann_run)) if corner else ev.tac_of(runs[tes_id])
    cyc = 0.0 if corner else f_(runs[tes_id]["cost_Storage_cycling_cost_EUR"]) - f_(runs[ref_id]["cost_Storage_cycling_cost_EUR"])
    s_i = ev.saving(t_ref, t_a)                                       # variant (i) = as run
    bet = ev.op_saving_B(s_i, *ann_run)
    a_t, a_c = ev.annuities("ii", parts, info["pcx"], ps["qsum_max"], pb["price_iii"])
    shift = sum(ann_run) - (a_t + a_c)
    s_ii = s_i.shift(shift)
    be = ev.breakeven_tank_price(bet, a_c, parts["f"], info["V"])
    s_pt = (t_ref.ub - t_a.ub) + shift
    qd = 0.0 if corner else info["qd_sum"]
    row = {**base, "status": "analytische Ecke" if corner else "ok", "missing": [], "pending": "",
           "valid": ps["qsum_max"] <= bound + 1e-6, "imprecise": t_ref.imprecise or t_a.imprecise,
           "balance_ok": all(runs[i].get("balance_status") == "ok" for i in need),
           "V_m3": info["V"], "E_MWh": info["E"], "dT_K": info["dT"], "cap_asrun_MW": info["P"],
           "P_used_MW": ps["qsum_max"], "h_at_cap": None if corner else sum(1 for a, b in zip(info["qc"], info["qd"]) if a + b >= info["P"] - 1e-6),
           "A_tank_EUR": a_t, "A_conn_EUR": a_c, "A_conn_asrun_EUR": ann_run[1], "A_tank_asrun_EUR": ann_run[0], "price_shift_EUR": shift,
           "B_lo": bet.lo, "B_hi": bet.hi, "S_T_i_lo": s_i.lo, "S_T_i_hi": s_i.hi, "S_T_lo": s_ii.lo, "S_T_hi": s_ii.hi,
           "S_T_resolved": s_ii.resolved, "verdict": s_ii.verdict("Speicher lohnt", "Speicher lohnt nicht"),
           "Strafe_EUR": cyc, "S_T_pt_with_penalty_EUR": s_pt, "S_T_pt_without_penalty_EUR": s_pt + cyc,
           "breakeven_lo": None if corner else be.lo, "breakeven_hi": None if corner else be.hi,
           "tank_EUR_per_m3": parts["tank_degr"] / info["V"], "f_annuity": parts["f"],
           "discharged_MWh": None if corner else qd,
           "cycles_per_a": None if corner else f_(runs[tes_id]["TES_cycles"]),
           "TAC_ref_lo": t_ref.lb, "TAC_ref_hi": t_ref.ub, "TAC_lo": t_a.lb, "TAC_hi": t_a.ub}
    if not corner:
        meas = sum(f_(runs[tes_id][c]) - f_(runs[ref_id][c]) for c in ("cost_Capex_cost_EUR", "cost_OM_fixed_cost_EUR", "cost_Activation_cost_EUR"))
        row["recon_measured_dInvest_EUR"], row["recon_model_EUR"], row["recon_dev_EUR"] = meas, sum(ann_run), meas - sum(ann_run)
    return row


def storage_rows(runs: dict) -> list[dict]:
    return [storage_row(runs, hk, site, wp) for (hk, site, wp) in PLANNED]


# ───────────────────────────── interaction I_S ─────────────────────────────
def interaction_row(runs: dict, hk: str, site: str, rows: dict) -> dict:
    ids = {"0": pid(hk, 0), "W": pid(hk, HPW), "T": pid(hk, 0, site), "WT": pid(hk, HPW, site)}
    base = {"HK": hk, "site": site, "structural": site == "source", "WP_MW": HPW, "wrg_unit_unconfirmed": wrg_flag(runs, ids["WT"], HPW)}
    t = {"0": point_tac(runs, hk, 0), "W": point_tac(runs, hk, HPW), "T": point_tac(runs, hk, 0, site), "WT": point_tac(runs, hk, HPW, site)}
    miss = [ids[x] for x in ("0", "W", "T", "WT") if t[x] is None and not (x == "T" and site == "source")]
    if site == "source" and t["T"] is None and ids["WT"] not in miss:
        miss.append(ids["WT"])
    if any(v is None for v in t.values()):
        return {**base, "status": "ausstehend", "pending": pending_label(sorted(set(miss), key=miss.index))}
    i_s = ev.interaction(t["0"], t["W"], t["T"], t["WT"])
    s_w, s_t, s_wt = ev.saving(t["0"], t["W"]), ev.saving(t["0"], t["T"]), ev.saving(t["0"], t["WT"])
    rT, rWT = rows[(hk, site, 0)], rows[(hk, site, HPW)]
    equal = abs(rT["cap_asrun_MW"] - rWT["cap_asrun_MW"]) < 1e-6
    d_ii = rWT["price_shift_EUR"] - rT["price_shift_EUR"]               # I_S priced per point (ii) = I_S(i) + (shift_WT - shift_T)
    verdict = "strukturell" if site == "source" else i_s.verdict("Komplemente", "Substitute")
    return {**base, "status": "ok", "pending": "", "imprecise": any(x.imprecise for x in t.values()), "analytic_corner_used": t["T"].source == "analytic",
            "cap_T_MW": rT["cap_asrun_MW"], "cap_WT_MW": rWT["cap_asrun_MW"], "equal_cap": equal,
            "S_W_lo": s_w.lo, "S_W_hi": s_w.hi, "S_T_lo": s_t.lo, "S_T_hi": s_t.hi, "S_WT_lo": s_wt.lo, "S_WT_hi": s_wt.hi,
            "I_S_lo": i_s.lo, "I_S_hi": i_s.hi, "I_S_resolved": i_s.resolved, "verdict": verdict,
            "I_S_priced_ii_lo": i_s.lo + d_ii, "I_S_priced_ii_hi": i_s.hi + d_ii, "dI_S_ii_EUR": d_ii,
            "S_T_at_WP8_ii_lo": rWT["S_T_lo"], "S_T_at_WP8_ii_hi": rWT["S_T_hi"]}


def interaction_rows(runs: dict, rows: list[dict]) -> list[dict]:
    by = {(r["HK"], r["site"], r["WP_MW"]): r for r in rows}
    out = []
    for hk in ("HK0", "HK2", "HK2RL35"):
        for site in SITES:
            if (hk, site, HPW) not in by:
                continue
            ready = all(by[(hk, site, w)]["status"] != "ausstehend" for w in (0, HPW))
            if ready and pid(hk, 0) in runs and pid(hk, HPW) in runs:
                out.append(interaction_row(runs, hk, site, by))
            else:
                miss = [i for i in (pid(hk, 0), pid(hk, HPW), pid(hk, 0, site), pid(hk, HPW, site)) if i not in runs and not (site == "source" and i == pid(hk, 0, site))]
                out.append({"HK": hk, "site": site, "structural": site == "source", "WP_MW": HPW, "status": "ausstehend",
                            "wrg_unit_unconfirmed": wrg_flag(runs, pid(hk, HPW, site), HPW), "pending": pending_label(miss)})
    return out


def site_rows(runs: dict, rows: list[dict]) -> list[dict]:
    """Hub against source at WP8 and EQUAL connection (50 MW both): S_T(hub) - S_T(source) = (TAC_source - TAC_hub) + price shifts."""
    by = {(r["HK"], r["site"], r["WP_MW"]): r for r in rows}
    out = []
    for hk in ("HK0", "HK2"):
        h, s = by[(hk, "hub", HPW)], by[(hk, "source", HPW)]
        base = {"HK": hk, "WP_MW": HPW, "wrg_unit_unconfirmed": wrg_flag(runs, h["id"], HPW)}
        if h["status"] == "ausstehend" or s["status"] == "ausstehend":
            out.append({**base, "status": "ausstehend", "pending": pending_label([i for r in (h, s) for i in r.get("missing", []) if i == r["id"]])})
            continue
        th, ts = ev.tac_of(runs[h["id"]]), ev.tac_of(runs[s["id"]])
        d = Iv(ts.lb - th.ub, ts.ub - th.lb).shift(h["price_shift_EUR"] - s["price_shift_EUR"])
        out.append({**base, "status": "ok", "pending": "", "S_T_hub_lo": h["S_T_lo"], "S_T_hub_hi": h["S_T_hi"], "S_T_source_lo": s["S_T_lo"],
                    "S_T_source_hi": s["S_T_hi"], "P_used_hub_MW": h["P_used_MW"], "P_used_source_MW": s["P_used_MW"],
                    "overlap": not (h["S_T_lo"] > s["S_T_hi"] or s["S_T_lo"] > h["S_T_hi"]),
                    "diff_lo": d.lo, "diff_hi": d.hi, "diff_verdict": d.verdict("Hub höher", "Quelle höher"),
                    "TAC_hub_minus_source_lo": th.lb - ts.ub, "TAC_hub_minus_source_hi": th.ub - ts.lb,
                    "imprecise": h["imprecise"] or s["imprecise"]})
    return out


# ───────────────────────────── HK2-RL ─────────────────────────────
def rl_table(runs: dict, rows: list[dict]) -> dict:
    """Per level (columns): WP0 and WP8 without storage. Reads dispatch/pipe files of the runs (feed lines at >= 99 % of the mass-flow limit)."""
    lv = {}
    pending = []
    for wp in (0, 8):
        for lvl in LEVELS:
            rid = pid(lvl, wp)
            if rid not in runs or dc.run_dir(runs, rid) is None:
                pending.append(rid)
                continue
            lv[(lvl, wp)] = dc.level_metrics(dc.Run(runs, rid))
    cols = {}
    st = {(r["HK"], r["site"], r["WP_MW"]): r for r in rows}
    for lvl in LEVELS:
        c = {"level": lvl, "label": LEVEL_LABEL[lvl]}
        for wp in (0, 8):
            x = lv.get((lvl, wp))
            if not x:
                c[f"status_WP{wp}"] = "ausstehend"
                continue
            ref0, ref2 = lv.get(("HK0", wp)), lv.get(("HK2", wp))
            c.update({f"status_WP{wp}": "ok", f"TAC_WP{wp}": x["tac"], f"imprecise_WP{wp}": x["imprecise"],
                      f"AVA_GWh_WP{wp}": x["gen"]["AVA_FEED_MW"], f"boiler_GWh_WP{wp}": x["gen"]["HWS_BOILER_MW"] + x["gen"]["HWW_BOILER_MW"],
                      f"sat_any_WP{wp}": x["sat_any"], f"sat_ava_WP{wp}": x["sat_h"]["ava_to_ost"], f"sat_bmhkw_WP{wp}": x["sat_h"]["bmhkw_to_ost"],
                      f"sat_gtost_WP{wp}": x["sat_h"]["gtost_to_ost"],
                      f"SCOP_WP{wp}": f_(runs[pid(lvl, wp)]["HP_SCOP"]) if wp else None,
                      f"HP_Qth_GWh_WP{wp}": f_(runs[pid(lvl, wp)]["HP_Qth_MWh"]) / 1e3 if wp else None,
                      f"wrg_WP{wp}": wrg_flag(runs, pid(lvl, wp), wp)})
            c[f"d_vs_HK0_WP{wp}"] = v13.diff_tac(x["tac"], ref0["tac"]) if ref0 else None
            c[f"d_vs_HK2_WP{wp}"] = v13.diff_tac(x["tac"], ref2["tac"]) if ref2 else None
            if ref0 and ref2:
                c[f"share_WP{wp}"] = v13.share_interval(c[f"d_vs_HK0_WP{wp}"], v13.diff_tac(ref2["tac"], ref0["tac"]))
            else:
                c[f"share_WP{wp}"] = None
        h8 = st.get((lvl, "hub", 8))
        c["storage"] = h8 if h8 else None
        c["storage_planned"] = (lvl, "hub", 8) in st
        cols[lvl] = c
    return {"cols": cols, "pending": pending}


# ───────────────────────────── old versus new ─────────────────────────────
def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def old_new(runs14: dict, rows: list[dict], isr: list[dict], rl: dict) -> dict:
    runs13 = ev.load_runs(True)
    end13 = {(r["HK"], r["site"], int(r["WP_MW"])): r for r in read_csv(V13_TABLES / "endtabelle.csv") if r["network"] == NET and r["variant"] == "ii"}
    endi13 = {(r["HK"], r["site"], int(r["WP_MW"])): r for r in read_csv(V13_TABLES / "endtabelle.csv") if r["network"] == NET and r["variant"] == "i"}
    is13 = {(r["HK"], r["site"]): r for r in read_csv(V13_TABLES / "t2_interaction_IS.csv") if r["network"] == NET}
    tac = []
    for rid in sorted(set(runs14) | {pid(hk, w, s) for (hk, s, w) in PLANNED if not (s == "source" and w == 0)} | {pid(l, w) for l in LEVELS for w in (0, 8)}):
        r14, r13 = runs14.get(rid), runs13.get(rid)
        parts = rid.split("-")
        wp, has_t = int(parts[2][2:]), parts[3] != "T0"
        row = {"id": rid, "WP_MW": wp, "wrg_unit_unconfirmed": wrg_flag(runs14, rid, wp), "wirkt": FIX_CLASS[(wp, has_t)]}
        if not r14:
            row.update({"status": "ausstehend", "pending": pending_label([rid])})
            tac.append(row)
            continue
        if not r13:
            row.update({"status": "v13 fehlt", "pending": ""})
            tac.append(row)
            continue
        t14, t13 = ev.tac_of(r14), ev.tac_of(r13)
        d = Iv(t14.lb - t13.ub, t14.ub - t13.lb)
        row.update({"status": "ok", "pending": "", "TAC13_lo": t13.lb, "TAC13_hi": t13.ub, "TAC14_lo": t14.lb, "TAC14_hi": t14.ub,
                    "d_lo": d.lo, "d_hi": d.hi, "d_UB": t14.ub - t13.ub, "resolved": d.resolved,
                    "imprecise13": t13.imprecise, "imprecise14": t14.imprecise})
        if has_t:
            key = (parts[1], parts[4], wp)
            e13 = endi13.get(key)
            row["cap13_MW"] = f_(e13["P_priced_MW"]) if e13 else None
            row["cap14_MW"] = next((x["cap_asrun_MW"] for x in rows if x["id"] == rid and x["status"] != "ausstehend"), None)
        tac.append(row)
    # derived values per comparable quantity
    der = []

    def add(kind, hk, site, wp, o13: Iv | None, o14: Iv | None, extra=""):
        row = {"quantity": kind, "HK": hk, "site": site or "", "WP_MW": wp, "extra": extra}
        if o14 is None:
            row.update({"status": "ausstehend"})
        elif o13 is None:
            row.update({"status": "v13 fehlt", "v14_lo": o14.lo, "v14_hi": o14.hi})
        else:
            d = diff_iv(o14, o13)
            row.update({"status": "ok", "v13_lo": o13.lo, "v13_hi": o13.hi, "v14_lo": o14.lo, "v14_hi": o14.hi, "d_lo": d.lo, "d_hi": d.hi, "resolved": d.resolved})
        der.append(row)

    for hk in ("HK0", "HK2", "HK2RL40", "HK2RL35"):
        a13 = (runs13.get(pid(hk, 0)), runs13.get(pid(hk, 8)))         # (WP0-T0, WP8-T0) of v13
        a14 = (runs14.get(pid(hk, 0)), runs14.get(pid(hk, 8)))         # (WP0-T0, WP8-T0) of v14
        if all(a13) and all(a14):
            s13 = ev.saving(ev.tac_of(a13[0]), ev.tac_of(a13[1]))
            s14 = ev.saving(ev.tac_of(a14[0]), ev.tac_of(a14[1]))
            add("Wärmepumpenwert S_W (WP8 gegen WP0, ohne Speicher)", hk, None, 8, s13, s14, "A2 + A3 wirken auf WP8; Datenfix auf beide")
        else:
            add("Wärmepumpenwert S_W (WP8 gegen WP0, ohne Speicher)", hk, None, 8, None, None)
    for r in rows:
        e = end13.get((r["HK"], r["site"], r["WP_MW"]))
        o13 = Iv(f_(e["S_T_lo"]), f_(e["S_T_hi"])) if e and e.get("S_T_lo") not in ("", None) else None
        o14 = Iv(r["S_T_lo"], r["S_T_hi"]) if r["status"] != "ausstehend" else None
        add("Speicherwert S_T (ii)", r["HK"], r["site"], r["WP_MW"], o13, o14,
            "" if not e else f"Anschluss v13 {f_(endi13[(r['HK'], r['site'], r['WP_MW'])]['P_priced_MW']):.1f} MW" + (f", genutzt {f_(e['P_used_max_MW']):.1f} MW" if e['P_used_max_MW'] else " (analytische Ecke)"))
    for r in isr:
        e = is13.get((r["HK"], r["site"]))
        o13 = Iv(f_(e["I_S_main_lo"]), f_(e["I_S_main_hi"])) if e and e.get("I_S_main_lo") not in ("", None) else None
        o14 = Iv(r["I_S_lo"], r["I_S_hi"]) if r["status"] == "ok" else None
        add("Interaktion I_S", r["HK"], r["site"], 8, o13, o14, f"v13: {e['verdict']}" if e else "")
    ava = {}
    for rr in read_csv(V13_TABLES / "hk2rl.csv"):
        ava[rr["HK"] if rr["HK"] in LEVELS else {"HK0 (Messung)": "HK0", "HK2 (RL 45)": "HK2", "HK2-RL40": "HK2RL40", "HK2-RL35": "HK2RL35"}.get(rr["level"], rr["level"])] = rr
    ava_rows = []
    for lvl in LEVELS:
        c, o = rl["cols"][lvl], ava.get(lvl)
        for wp in (0, 8):
            col = "AVA_GWh_WP%d" % wp
            r13 = runs13.get(pid(lvl, wp))
            sat13 = None
            try:                                              # the v13 result files may have been moved; then the column stays empty
                if r13 and dc.run_dir(runs13, pid(lvl, wp)) is not None:
                    sat13 = dc.level_metrics(dc.Run(runs13, pid(lvl, wp)))["sat_any"]
            except Exception:                                 # noqa: BLE001
                sat13 = None
            ava_rows.append({"HK": lvl, "WP_MW": wp, "AVA13_GWh": f_(o[col]) if o and o.get(col) else None, "AVA14_GWh": c.get(col),
                             "boiler13_GWh": f_(o["boiler_th_GWh_WP0"]) if o and wp == 0 else None, "boiler14_GWh": c.get(f"boiler_GWh_WP{wp}"),
                             "sat13_h": sat13, "sat14_h": c.get(f"sat_any_WP{wp}"),
                             "SCOP13": f_(r13["HP_SCOP"]) if r13 and wp and r13.get("HP_SCOP") else None, "SCOP14": c.get(f"SCOP_WP{wp}"),
                             "HP13_GWh": f_(r13["HP_Qth_MWh"]) / 1e3 if r13 and wp and r13.get("HP_Qth_MWh") else None, "HP14_GWh": c.get(f"HP_Qth_GWh_WP{wp}")})
    return {"tac": tac, "derived": der, "ava": ava_rows}


# ───────────────────────────── markdown ─────────────────────────────
def head_status(rows: list[dict], isr: list[dict]) -> str:
    pend = sorted({i for r in rows for i in r.get("missing", [])} | {i.split("(")[-1].rstrip(")") for r in isr if r["status"] == "ausstehend" for i in r["pending"].split(", ") if "(" in i})
    return ("Noch nicht gerechnet (Zeilen „ausstehend“, werden beim erneuten Lauf dieses Skripts gefüllt): "
            + (pending_label(pend) if pend else "keine") + ".")


def storage_label(r: dict) -> str:
    return {"hub": "Hub", "source": "Quelle"}[r["site"]]


def markdown_endtabelle(rows: list[dict], isr: list[dict], sr: list[dict]) -> str:
    L = ["# Endtabelle v14 (Teil C) — Speicherwert, Aufteilung, Interaktion\n",
         "Erzeugt von `scripts/paper_2/v14_eval.py` (ohne Solver) aus `runs_v14.csv`. Alle Werte k€/a als Intervall aus den zertifizierten Schranken (UB/LB), "
         "sofern nicht anders angegeben; Speicherwert **S_T = TAC_ref − TAC_T**, Referenz = gleiches Design ohne Speicher (gleiche WP, gleiche HK). "
         "**B = S_T + A_tank + A_conn** (Betriebseinsparung inkl. Wirkung der Zyklenstrafe, für alle Preisvarianten gleich). Netz: nur Stadtbach (Memmingen gesperrt bis A6 Q1/Q2).\n",
         "**v14-Besonderheiten:** (1) Anschlussleistung des Speichers ist ein **fester Eingang von 50 MW** für jeden Speicherpunkt (Hub und Quelle, A5; keine `-cap`-Varianten). "
         "(2) Der Tank wird in jedem v14-Lauf degressiv bepreist; Variante (i) wie gerechnet = Variante (ii) beim Tank, sie unterscheiden sich nur in der Anbindung "
         "(50 MW gegen genutzte Spitze). (3) **Variante (ii) führt**: Anbindung = tatsächlich genutzte Höchstleistung max(Q_lade + Q_entlade). Variante (iii) (ΔT-skalierte Leitungsgrenze) entfällt, "
         "weil kein Lauf mehr als 50 MW nutzen kann. (4) **Bindet der Anschluss** (Spalte „h am Limit“ > 0), ist der Speicherwert eine Untergrenze dessen, was ein größerer Anschluss brächte; "
         "die Aussage „Anschluss 50 MW reicht“ ist dann nicht belegt. (5) Punkte mit Wärmepumpe tragen `wrg_unit_unconfirmed = " + WRG_FLAG_HP + "` (" + WRG_FLAG_TXT + "), WP0 `no_hp`.\n",
         "**Zyklenstrafe:** 2 €/MWh ohne Quelle. Hauptergebnis ist das Intervall **mit** Strafe; daneben je Punkt die Punktschätzung **ohne** Strafe = (UB_ref − UB_T) + Preisverschiebung + Strafe "
         "— eine Punktschätzung auf Basis der besten bekannten Lösungen, keine Schranke.\n",
         head_status(rows, isr) + "\n"]
    L.append("## E1  Hauptvariante (ii): Speicherwert aufgeteilt in Betrieb, Tank und Anschluss\n")
    L.append("S_T = B − Tank − Anschluss. Break-even-Tankpreis = Tankpreis, bei dem S_T = 0 wird (Anschluss wie in der Zeile; Strafe in B enthalten); negativ heißt: B deckt schon die Anbindung allein nicht.\n")
    L.append("| HK | Standort | WP | wrg_unit_unconfirmed | Status | **Betrieb B** | Tank A_tank | Anschluss A_conn | **S_T (ii)** | Urteil | **S_T ohne Strafe (Punkt)** | Strafe | Break-even Tankpreis [€/m³] | angesetzt [€/m³] | imprecise |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        if r["status"] == "ausstehend":
            L.append(f"| {r['HK']} | {storage_label(r)} | {r['WP_MW']} | {r['wrg_unit_unconfirmed']} | **ausstehend** ({r['pending']}) | – | – | – | – | – | – | – | – | – | – |")
            continue
        L.append(f"| {r['HK']} | {storage_label(r)} | {r['WP_MW']} | {r['wrg_unit_unconfirmed']} | {r['status']} | {iv_k(r['B_lo'], r['B_hi'])} | {k(r['A_tank_EUR'])} | {k(r['A_conn_EUR'])} | "
                 f"**{iv_k(r['S_T_lo'], r['S_T_hi'])}** | {r['verdict']} | {k(r['S_T_pt_without_penalty_EUR'])} | {k(r['Strafe_EUR'])} | "
                 f"{'n/a (Ecke)' if r['corner'] else iv_d(r['breakeven_lo'], r['breakeven_hi'])} | {m(r['tank_EUR_per_m3'], 0)} | {'ja' if r['imprecise'] else ''} |")
    L.append("\n## E2  Variante (i) wie gerechnet neben (ii)\n")
    L.append("| HK | Standort | WP | Anschluss als gerechnet [MW] | genutzte Spitze [MW] | h am Limit | A_conn (i) | A_conn (ii) | S_T (i) wie gerechnet | **S_T (ii)** |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        if r["status"] == "ausstehend":
            L.append(f"| {r['HK']} | {storage_label(r)} | {r['WP_MW']} | – | – | – | – | – | – | **ausstehend** ({r['pending']}) |")
            continue
        L.append(f"| {r['HK']} | {storage_label(r)} | {r['WP_MW']} | {r['cap_asrun_MW']:.1f} | {r['P_used_MW']:.1f} | {'' if r['h_at_cap'] is None else r['h_at_cap']} | "
                 f"{k(r['A_conn_asrun_EUR'])} | {k(r['A_conn_EUR'])} | {iv_k(r['S_T_i_lo'], r['S_T_i_hi'])} | **{iv_k(r['S_T_lo'], r['S_T_hi'])}** |")
    L.append("\n## E3  Kennzahlen je Speicherpunkt (Hauptvariante ii)\n")
    L.append("| HK | Standort | WP | V [m³] | ΔT_TES [K] | B/MWh Kap. [€/(MWh·a)] | B/MWh entladen [€/MWh] | entladen [MWh] | Zyklen/a |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        if r["status"] == "ausstehend":
            continue
        qd = r["discharged_MWh"]
        L.append(f"| {r['HK']} | {storage_label(r)} | {r['WP_MW']} | {m(r['V_m3'], 0)} | {r['dT_K']:.2f} | {'n/a (Ecke)' if r['corner'] else iv_d(r['B_lo'] / r['E_MWh'], r['B_hi'] / r['E_MWh'])} | "
                 f"{'n/a' if not qd else iv_d(r['B_lo'] / qd, r['B_hi'] / qd, 1)} | {'n/a' if qd is None else m(qd, 0)} | {'n/a' if r['cycles_per_a'] is None else m(r['cycles_per_a'])} |")
    L.append("\n## E4  Interaktionsterm I_S = S_WT − S_W − S_T (WP × Speicher), Hub und Quelle\n")
    L.append("I_S > 0: Komplemente, < 0: Substitute; Intervall aus den zertifizierten Schranken. Alle v14-Speicherpunkte tragen denselben Anschluss (50 MW); dann heben sich Tank- und Anschlussannuität exakt auf, "
             "I_S ist von der Preisvariante unabhängig (Spalte „je Punkt bepreist (ii)“ nur zur Information: Verschiebung ΔI_S = Preisverschiebung(WT) − Preisverschiebung(T)). "
             "An der Quelle ist der WP0-Punkt die **analytische Ecke** (Tank ohne Wärmepumpe nicht ladbar): I_S ist dort **strukturell**, kein Befund über Dispatch.\n")
    L.append("| HK | Standort | wrg_unit_unconfirmed | Anschluss T / WT [MW] | **I_S (gleicher Anschluss)** | Urteil | je Punkt bepreist (ii) [Info] | ΔI_S | S_W | S_T (WP0) | S_WT | imprecise |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in isr:
        if r["status"] == "ausstehend":
            L.append(f"| {r['HK']} | {'Quelle' if r['site'] == 'source' else 'Hub'} | {r['wrg_unit_unconfirmed']} | – | **ausstehend** ({r['pending']}) | – | – | – | – | – | – | – |")
            continue
        L.append(f"| {r['HK']} | {'Quelle' if r['site'] == 'source' else 'Hub'} | {r['wrg_unit_unconfirmed']} | {r['cap_T_MW']:.1f} / {r['cap_WT_MW']:.1f} | **{iv_k(r['I_S_lo'], r['I_S_hi'])}** | "
                 f"**{r['verdict']}** | {iv_k(r['I_S_priced_ii_lo'], r['I_S_priced_ii_hi'])} | {k(r['dI_S_ii_EUR'])} | "
                 f"{iv_k(r['S_W_lo'], r['S_W_hi'])} | {iv_k(r['S_T_lo'], r['S_T_hi'])} | {iv_k(r['S_WT_lo'], r['S_WT_hi'])} | {'ja' if r['imprecise'] else ''} |")
    L.append("\n## E5  Hub gegen Quelle bei WP = 8 und gleichem Anschluss (50 MW)\n")
    L.append("Überlappen die Intervalle von S_T(Hub) und S_T(Quelle), gilt „nicht getrennt“; die letzte Spalte ist die schärfere Differenz S_T(Hub) − S_T(Quelle) = (TAC_Quelle − TAC_Hub) + Preisverschiebung "
             "(die gemeinsame Referenz hebt sich auf).\n")
    L.append("| HK | wrg_unit_unconfirmed | S_T Hub (ii) | S_T Quelle (ii) | Spitze Hub / Quelle [MW] | Intervalle überlappen | S_T(Hub) − S_T(Quelle) | Urteil | TAC Hub − TAC Quelle | imprecise |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in sr:
        if r["status"] == "ausstehend":
            L.append(f"| {r['HK']} | {r['wrg_unit_unconfirmed']} | **ausstehend** ({r['pending']}) | – | – | – | – | – | – | – |")
            continue
        L.append(f"| {r['HK']} | {r['wrg_unit_unconfirmed']} | {iv_k(r['S_T_hub_lo'], r['S_T_hub_hi'])} | {iv_k(r['S_T_source_lo'], r['S_T_source_hi'])} | {r['P_used_hub_MW']:.1f} / {r['P_used_source_MW']:.1f} | "
                 f"{'ja' if r['overlap'] else 'nein'} | {iv_k(r['diff_lo'], r['diff_hi'])} | **{r['diff_verdict']}** | {iv_k(r['TAC_hub_minus_source_lo'], r['TAC_hub_minus_source_hi'])} | {'ja' if r['imprecise'] else ''} |")
    return "\n".join(L) + "\n"


def markdown_hk2rl(rl: dict) -> str:
    cols = rl["cols"]
    L = ["# HK2-RL v14 — konstanter Rücklauf 40 / 35 °C (Vorlauf = HK2-Heizkurve)\n",
         "Erzeugt von `scripts/paper_2/v14_eval.py` (ohne Solver). M€/a bzw. GWh/a, Intervalle aus den zertifizierten Schranken. Der HK2-Nachteil ist TAC(HK2) − TAC(HK0) ohne Speicher; „verbleibt“ ist der Anteil davon, "
         "der bei der jeweiligen Rücklaufstufe noch besteht. **Stunden mit voller Einspeiseleitung** = Stunden, in denen mindestens eine der drei Einspeiseleitungen (AVA, BMHKW, GT-Ost → Ost) mit ≥ 99 % ihres "
         "Massenstromlimits läuft; je Leitung darunter. **SCOP** = Jahreswärme der Wärmepumpe / Jahresstrom (`HP_SCOP`, ohne Speicher). WP-Punkte (WP8) tragen `wrg_unit_unconfirmed = " + WRG_FLAG_HP + "`; "
         "WP0 `no_hp`. Es gibt in v14 keinen RL40-Speicherpunkt; RL35 hat zwei Hub-Speicherpunkte (B5 WP8, B7 WP0).\n",
         "| Größe | " + " | ".join(c["label"] for c in cols.values()) + " |", "|---|" + "---|" * len(cols)]

    def line(name, f):
        L.append(f"| {name} | " + " | ".join(f(c) for c in cols.values()) + " |")

    def ok(c, wp):
        return c.get(f"status_WP{wp}") == "ok"

    for wp in (0, 8):
        tag = f"WP{wp}-T0" + (f"  (wrg_unit_unconfirmed = {WRG_FLAG_HP})" if wp else "  (no_hp)")
        line(f"**{tag}**", lambda c: "")
        line(f"TAC WP{wp}-T0 [M€/a]", lambda c, wp=wp: iv_m(Iv(c[f"TAC_WP{wp}"].lb, c[f"TAC_WP{wp}"].ub)) + (" (imprecise)" if c[f"imprecise_WP{wp}"] else "") if ok(c, wp) else "ausstehend")
        line("TAC − TAC(HK0) [M€/a]", lambda c, wp=wp: iv_m(c.get(f"d_vs_HK0_WP{wp}")) if ok(c, wp) else "–")
        line("TAC − TAC(HK2) [M€/a]", lambda c, wp=wp: iv_m(c.get(f"d_vs_HK2_WP{wp}")) if ok(c, wp) else "–")
        line("Anteil des HK2-Nachteils, der verbleibt", lambda c, wp=wp: "–" if not ok(c, wp) or c.get(f"share_WP{wp}") is None else
             f"[{100 * c[f'share_WP{wp}'].lo:.0f} %; {100 * c[f'share_WP{wp}'].hi:.0f} %]")
        line("AVA-Wärme [GWh/a]", lambda c, wp=wp: m(c.get(f"AVA_GWh_WP{wp}")) if ok(c, wp) else "–")
        line("Gaskessel [GWh/a]", lambda c, wp=wp: m(c.get(f"boiler_GWh_WP{wp}")) if ok(c, wp) else "–")
        line("Stunden mit voller Einspeiseleitung (≥ 99 %, irgendeine)", lambda c, wp=wp: f"{c[f'sat_any_WP{wp}']:,}" if ok(c, wp) else "–")
        line("… davon AVA-Leitung / BMHKW / GT-Ost", lambda c, wp=wp: f"{c[f'sat_ava_WP{wp}']:,} / {c[f'sat_bmhkw_WP{wp}']:,} / {c[f'sat_gtost_WP{wp}']:,}" if ok(c, wp) else "–")
        if wp:
            line("SCOP Wärmepumpe", lambda c: f"{c['SCOP_WP8']:.2f}" if ok(c, 8) else "–")
            line("Wärmepumpe Wärme [GWh/a]", lambda c: m(c["HP_Qth_GWh_WP8"]) if ok(c, 8) else "–")
    L.append("| **Speicher (Hub, WP8, Variante ii)** | " + " | ".join("" for _ in cols) + " |")

    def stor(c, fld):
        s = c["storage"]
        if not c["storage_planned"]:
            return "nicht gerechnet"
        if s["status"] == "ausstehend":
            return f"ausstehend ({s['pending']})"
        return fld(s)

    line("Speicherwert S_T WP8 Hub (ii) [k€/a]", lambda c: stor(c, lambda s: iv_k(s["S_T_lo"], s["S_T_hi"])))
    line("… Punktschätzung ohne Strafe [k€/a]", lambda c: stor(c, lambda s: k(s["S_T_pt_without_penalty_EUR"])))
    line("Betrieb B / Tank / Anschluss [k€/a]", lambda c: stor(c, lambda s: f"{iv_k(s['B_lo'], s['B_hi'])} / {k(s['A_tank_EUR'])} / {k(s['A_conn_EUR'])}"))
    line("Break-even Tankpreis [€/m³]", lambda c: stor(c, lambda s: iv_d(s["breakeven_lo"], s["breakeven_hi"])))
    return "\n".join(L) + "\n"


def markdown_alt_neu(res: dict, rl: dict) -> str:
    L = ["# Alt gegen neu: v13 gegen v14 je vergleichbarem Punkt\n",
         "Erzeugt von `scripts/paper_2/v14_eval.py` (ohne Solver). v13 = `runs_v12.csv` überlagert von `runs_v13.csv` (Eingänge 3 h gehalten, Wärmequellenlimit auf Ausgangsbasis, COP an der Zuleitungstemperatur); "
         "v14 = `runs_v14.csv` (Datenfix A1, Quellgrenze A2, COP-Senkeneintritt A3, einheitlicher Anschluss A5). Intervalle: Differenz zweier unabhängiger zertifizierter Intervalle, "
         "Δ = [unten₁₄ − oben₁₃; oben₁₄ − unten₁₃]; „aufgelöst“ = Δ enthält die 0 nicht. Positive Δ der TAC = v14 teurer.\n",
         "**Was die Punkte isolieren (ohne weiteren Solver nicht feiner trennbar):** WP0-T0 hat weder Wärmepumpe noch Speicher → die Änderung ist **allein der Datenfix** (A1). "
         "WP8-T0 trägt zusätzlich den Modellfix der Wärmepumpe (A2, A3). Speicherpunkte tragen zusätzlich den einheitlichen Anschluss (A5; v13: je Punkt 94,9 / 146 MW, v14: 50 MW), "
         "dessen Wirkung vom Modellfix nicht getrennt werden kann, ohne neu zu rechnen. Der **Modellfix** ist daher am sichtbarsten als Änderung des Wärmepumpenwerts S_W gegenüber der Datenfix-Änderung der WP0-Punkte.\n",
         "**Gültigkeit der v13-Zahlen:** alle v13-Werte stammen aus 3 h gehaltenen Eingängen und gelten als überholt; dieser Vergleich zeigt, *wie groß* der Unterschied ist, nicht dass v13 ein Referenzwert wäre. "
         "Memmingen ist nicht neu gerechnet (gesperrt) und fehlt.\n"]
    L.append("## A  Zielfunktion (TAC) je Punkt\n")
    L.append("| Punkt | wrg_unit_unconfirmed | was der Punkt isoliert | Anschluss v13 → v14 [MW] | TAC v13 [M€/a] | TAC v14 [M€/a] | Δ TAC v14 − v13 [M€/a] | aufgelöst | Δ bester Wert (UB) [k€/a] |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for r in res["tac"]:
        if r["status"] != "ok":
            L.append(f"| {r['id']} | {r['wrg_unit_unconfirmed']} | {r['wirkt']} | – | – | – | **{r['status']}**{(' (' + r['pending'] + ')') if r.get('pending') else ''} | – | – |")
            continue
        cap = f"{m(r.get('cap13_MW'))} → {m(r.get('cap14_MW'))}" if "cap14_MW" in r else "–"
        L.append(f"| {r['id']} | {r['wrg_unit_unconfirmed']} | {r['wirkt']} | {cap} | {iv_m(Iv(r['TAC13_lo'], r['TAC13_hi']))} | {iv_m(Iv(r['TAC14_lo'], r['TAC14_hi']))} | "
                 f"{iv_m(Iv(r['d_lo'], r['d_hi']))} | {'ja' if r['resolved'] else 'nein'} | {k(r['d_UB'])} |")
    L.append("\n## B  Abgeleitete Größen: Wärmepumpenwert, Speicherwert, Interaktion (k€/a)\n")
    L.append("| Größe | HK | Standort | WP | v13 | v14 | Δ (v14 − v13) | aufgelöst | Bemerkung |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for r in res["derived"]:
        if r["status"] == "ausstehend":
            L.append(f"| {r['quantity']} | {r['HK']} | {r['site']} | {r['WP_MW']} | – | **ausstehend** | – | – | {r['extra']} |")
        elif r["status"] == "v13 fehlt":
            L.append(f"| {r['quantity']} | {r['HK']} | {r['site']} | {r['WP_MW']} | – | {iv_k(r['v14_lo'], r['v14_hi'])} | – | – | v13 nicht vorhanden. {r['extra']} |")
        else:
            L.append(f"| {r['quantity']} | {r['HK']} | {r['site']} | {r['WP_MW']} | {iv_k(r['v13_lo'], r['v13_hi'])} | {iv_k(r['v14_lo'], r['v14_hi'])} | {iv_k(r['d_lo'], r['d_hi'])} | "
                     f"{'ja' if r['resolved'] else 'nein'} | {r['extra']} |")
    L.append("\n## C  AVA-Wärme, Gaskessel, volle Einspeiseleitung, Wärmepumpe: v13 gegen v14 (ohne Speicher)\n")
    L.append("Stunden voll = mindestens eine der drei Einspeiseleitungen bei ≥ 99 % ihres Massenstromlimits (`v13_decomp`). SCOP und Wärmepumpenwärme nur bei WP8. "
             "„–“ = in v13 nicht ausgewiesen bzw. Ergebnisdatei nicht mehr vorhanden.\n")
    L.append("| HK | WP | AVA v13 [GWh/a] | AVA v14 | Δ | Gaskessel v13 (WP0) | Gaskessel v14 | Stunden voll v13 | Stunden voll v14 | SCOP v13 | SCOP v14 | WP-Wärme v13 [GWh/a] | WP-Wärme v14 |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in res["ava"]:
        d = None if r["AVA13_GWh"] is None or r["AVA14_GWh"] is None else r["AVA14_GWh"] - r["AVA13_GWh"]
        L.append(f"| {r['HK']} | {r['WP_MW']} | {m(r['AVA13_GWh'])} | {m(r['AVA14_GWh'])} | {m(d)} | {m(r['boiler13_GWh'])} | {m(r['boiler14_GWh'])} | "
                 f"{m(r['sat13_h'], 0)} | {m(r['sat14_h'], 0)} | {m(r['SCOP13'], 2)} | {m(r['SCOP14'], 2)} | {m(r['HP13_GWh'])} | {m(r['HP14_GWh'])} |")
    return "\n".join(L) + "\n"


# ───────────────────────────── csv / main ─────────────────────────────
def write_csv(name: str, rows: list[dict]) -> None:
    if not rows:
        return
    flat = []
    for r in rows:
        flat.append({kk: (";".join(v) if isinstance(v, list) else v) for kk, v in r.items() if not isinstance(v, (Iv, dict))})
    keys = list(dict.fromkeys(kk for r in flat for kk in r))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(flat)


def rl_csv_rows(rl: dict) -> list[dict]:
    out = []
    for c in rl["cols"].values():
        row = {}
        for kk, v in c.items():
            if kk == "storage":
                continue
            if isinstance(v, ev.Tac):
                row[kk + "_lo"], row[kk + "_hi"] = v.lb, v.ub
            elif isinstance(v, Iv):
                row[kk + "_lo"], row[kk + "_hi"] = v.lo, v.hi
            else:
                row[kk] = v
        s = c["storage"]
        if s and s["status"] != "ausstehend":
            row.update({"hub_S_T_lo": s["S_T_lo"], "hub_S_T_hi": s["S_T_hi"], "hub_B_lo": s["B_lo"], "hub_B_hi": s["B_hi"]})
        out.append(row)
    return out


def main() -> int:
    runs = load_v14()
    bad = balance_gate(runs)
    if bad:
        print("STOP: v14 runs without balance_status == ok:", bad)
        return 2
    rows = storage_rows(runs)
    isr = interaction_rows(runs, rows)
    sr = site_rows(runs, rows)
    rl = rl_table(runs, rows)
    res = old_new(runs, rows, isr, rl)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "endtabelle.md").write_text(markdown_endtabelle(rows, isr, sr), encoding="utf-8")
    (OUT / "hk2rl.md").write_text(markdown_hk2rl(rl), encoding="utf-8")
    (OUT / "alt_gegen_neu.md").write_text(markdown_alt_neu(res, rl), encoding="utf-8")
    write_csv("endtabelle.csv", rows)
    write_csv("t2_interaction_IS.csv", isr)
    write_csv("standort_vergleich.csv", sr)
    write_csv("hk2rl.csv", rl_csv_rows(rl))
    write_csv("alt_gegen_neu.csv", res["tac"] + res["derived"] + res["ava"])
    write_csv("abgleich_kostenzeilen.csv", [{"id": r["id"], "measured_dInvest_EUR": r["recon_measured_dInvest_EUR"], "model_EUR": r["recon_model_EUR"],
                                             "dev_EUR": r["recon_dev_EUR"], "ok": abs(r["recon_dev_EUR"]) < 1.0} for r in rows if r.get("recon_dev_EUR") is not None])
    solved = [r for r in rows if r["status"] != "ausstehend"]
    badr = [r["id"] for r in rows if r.get("recon_dev_EUR") is not None and abs(r["recon_dev_EUR"]) >= 1.0]
    print(f"v14 tables -> {OUT}; runs {len(runs)}; storage rows solved {len(solved)}/{len(rows)}; "
          f"pending {[r['id'] for r in rows if r['status'] == 'ausstehend']}; reconciliation deviations {badr}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
