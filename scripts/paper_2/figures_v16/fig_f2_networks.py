"""F2 The two networks, topology as modelled (190 mm, 2 panels). No solver, nothing typed in (R1).

Both models are trees (no loop, see v16/tables/netzgroessen.csv). Drawing: root = hub node, vertical position = number of pipes from the hub, horizontal position = order of the
branches; this is a schematic of the topology, NOT a map, and pipe lengths are not drawn (order v16). Line width = pipe diameter, consumer symbol area = annual heat of the node,
generators by type, hub TES site and the alternative store site (the heat-pump site) marked, the three feed lines of DHN-A in orange (their mass-flow limit binds in the lowered-supply
runs, v16/tables/netzgroessen.csv and hk2rl.csv). Node names are replaced by running numbers (R4). No percentage shares (v16.1).
Sources: pipes.csv, nodes_summary.csv of one lowered-supply run per network; asset list of the node from the network configuration; store sites from the site list of the run table.
usage: python scripts/paper_2/figures_v16/fig_f2_networks.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _data_v16 as dv  # noqa: E402
import _style_v16 as st  # noqa: E402
from matplotlib.gridspec import GridSpec  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

NL = chr(10)
NETS = {"A": dict(name="DHN-A", rid="SB-HK2-WP0-T146-hub", cfg="configs/paper_2/Stadtbach_topo.yaml", root="j_hkw", hp_site="j_man", pre="A"),
        "B": dict(name="DHN-B", rid="MM-HK2-WP0-T14-hub", cfg="configs/paper_2/Memmingen_P2_base.yaml", root="j_9", hp_site="j_12", pre="B")}
ABBR = {"hkw": "GCHP", "gtost": "GT", "bmhkw": "BCHP", "ava_feed": "WI", "hws_boiler": "GB", "hww_boiler": "GB", "p2h_existing": "EB", "tes_sb": "hub TES",
        "chp_main": "CHP", "gasboiler_main": "GB", "biomass_main": "BM", "tes_main": "hub TES"}        # zero-capacity candidate assets (HP, EK) are not shown
GEN_COL = {"GCHP": st.INK, "GT": st.INK, "BCHP": st.INK, "WI": st.INK, "GB": st.INK, "BB": st.INK, "EB": st.INK}


def layout(g: nx.Graph, root: str, length: dict):
    """tree layout: x = leaf order (children ordered by subtree size, largest in the middle is not needed), y = distance from the root along the pipes [km]."""
    t = nx.bfs_tree(g, root)
    dist = {root: 0.0}
    for u, v in nx.bfs_edges(g, root):
        dist[v] = dist[u] + length[frozenset((u, v))]
    size = {n: len(nx.descendants(t, n)) + 1 for n in t}
    pos, k = {}, [0]

    def rec(n):
        ch = sorted(t.successors(n), key=lambda c: -size[c])
        if not ch:
            pos[n] = k[0]
            k[0] += 1
            return
        for c in ch:
            rec(c)
        pos[n] = float(np.mean([pos[c] for c in ch]))
    rec(root)
    return t, {n: (pos[n], dist[n] / 1e3) for n in t}


def build():
    family = st.apply("serif")
    runs = dv.load_runs()                                                                  # R2
    fd = dv.FigData("F2")
    fig = st.new_figure(190, 112)
    gs = GridSpec(1, 2, figure=fig, left=0.065, right=0.992, top=0.92, bottom=0.17, wspace=0.10, width_ratios=[1.55, 1.0])
    for gi, (key, net) in enumerate(NETS.items()):
        ax = fig.add_subplot(gs[gi])
        assert runs.loc[net["rid"], "point_status"] in dv.OK_STATUS
        d = dv.run_dir(net["rid"], runs)
        pipes, nodes = pd.read_csv(d / "pipes.csv"), pd.read_csv(d / "nodes_summary.csv").set_index("node_id")
        cfg = yaml.safe_load((dv.ROOT / net["cfg"]).read_text(encoding="utf-8"))
        assets = {n: v.get("assets", []) for n, v in cfg["network"]["nodes"].items() if isinstance(v, dict)}
        g = nx.Graph()
        length, diam, feeder = {}, {}, {}
        for r in pipes.itertuples(index=False):
            u, v = r[1], r[2]
            g.add_edge(u, v)
            length[frozenset((u, v))], diam[frozenset((u, v))] = 1000.0, float(r.diameter_mm)          # unit length: topology only, no real lengths
            feeder[frozenset((u, v))] = str(r[0]) in dv.FEED_PIPES
        assert nx.is_tree(g) and g.number_of_nodes() == len(nodes) == len(pipes) + 1                   # tree as modelled
        t, pos = layout(g, net["root"], length)
        order = sorted(t.nodes, key=lambda n: (pos[n][1], pos[n][0]))
        anon = {n: f"{net['pre']}{i + 1:02d}" for i, n in enumerate(order)}
        dmin, dmax = min(diam.values()), max(diam.values())
        for u, v in t.edges:
            e = frozenset((u, v))
            lw = 0.5 + 3.2 * (diam[e] - dmin) / max(dmax - dmin, 1)
            ax.plot([pos[u][0], pos[v][0]], [pos[u][1], pos[v][1]], color=st.WORSE if feeder[e] else st.REF, linewidth=lw, solid_capstyle="round", zorder=2)
            fd.add("a" if key == "A" else "b", "pipe", f"{anon[u]} to {anon[v]}", value=diam[e], unit="mm", source_file="pipes.csv of the lowered-supply run", source_sel=net["name"],
                   source_col="diameter_mm", note="feed line of DHN-A (mass-flow limit binds)" if feeder[e] else "")
        heat = nodes["Q_demand_total_mwh"] / 1e3
        hmax = float(heat.max())
        for n in t.nodes:
            x, y = pos[n]
            ntype = nodes.loc[n, "node_type"]
            gens = [ABBR[a] for a in assets.get(n, []) if a in ABBR]
            is_hub, is_hp = n == net["root"], n == net["hp_site"]
            if gens:
                names = []
                for a in gens:
                    if a not in names:
                        names.append(a)
                ax.scatter([x], [y], s=34, marker="s", color=st.INK_SOFT, zorder=4, linewidths=0)
                lab = ", ".join(a for a in names if a != "hub TES")
                near = sorted([m for m in t.nodes if any(a in ABBR for a in assets.get(m, [])) and abs(pos[m][1] - y) < 0.2 and abs(pos[m][0] - x) < 2.2 and not (m in (net["root"],))],
                              key=lambda m: pos[m][0])
                if len(near) > 1 and n in near:                                       # crowded cluster: centred labels below the symbols, alternating depth
                    ax.annotate(lab, (x, y), xytext=(0, -9 - 10.5 * (near.index(n) % 2)), textcoords="offset points", fontsize=st.FS_NOTE, color=st.INK, va="top", ha="center", zorder=6)
                else:
                    off = 11 if (is_hub or is_hp) else 5
                    if is_hub and key == "B":                                           # hub sits at the right edge of the panel: label to the left
                        ax.annotate(lab, (x, y), xytext=(-off, -1), textcoords="offset points", fontsize=st.FS_NOTE, color=st.INK, va="center", ha="right", zorder=6)
                    else:
                        ax.annotate(lab, (x, y), xytext=(off, -1), textcoords="offset points", fontsize=st.FS_NOTE, color=st.INK, va="center", ha="left", zorder=6)
            if is_hub:
                ax.scatter([x], [y], s=150, marker="o", facecolor="none", edgecolor=st.STORAGE, linewidths=1.8, zorder=5)
                ax.annotate("hub TES", (x, y), xytext=(0, 11), textcoords="offset points", fontsize=st.FS_NOTE, color=st.STORAGE, va="bottom", ha="center", zorder=6, fontweight="bold")
            if is_hp:
                ax.scatter([x], [y], s=150, marker="o", facecolor="none", edgecolor=st.HP, linewidths=1.8, zorder=5)
                ax.annotate("HP site" if key == "A" else "hypothetical" + NL + "HP site (existing" + NL + "node, no HP today)", (x, y), xytext=((0, -11) if key == "A" else (-11, 0)), textcoords="offset points",
                            fontsize=st.FS_NOTE, color=st.HP, va="top" if key == "A" else "center", ha="center" if key == "A" else "right", zorder=6, fontweight="bold" if key == "A" else "normal",
                            linespacing=1.05)
            if ntype in ("consumer", "mixed") and not gens:
                s = 9 + 95 * np.sqrt(float(heat[n]) / hmax)
                ax.scatter([x], [y], s=s, marker="o", color="white" if is_hp else st.REF, edgecolor=st.INK_SOFT if is_hp else st.REF, linewidths=0.6, zorder=3)
            elif not gens:
                ax.scatter([x], [y], s=9, marker="o", color=st.INK_SOFT, zorder=3, linewidths=0)
            fd.add("a" if key == "A" else "b", "node", anon[n], value=float(heat[n]), unit="GWh/a", source_file="nodes_summary.csv of the lowered-supply run", source_sel=net["name"],
                   source_col="Q_demand_total_mwh (/1e3)", note=f"type {ntype}; pipes from hub {pos[n][1]:.0f}; generators {', '.join(gens) if gens else 'none'}" + ("; hub node" if is_hub else "")
                   + ("; HP site" if is_hp else ""))
        ax.set_ylim(max(p[1] for p in pos.values()) + 0.6, -0.9)
        ax.set_xlim(-0.8 if key == "A" else -4.2, max(p[0] for p in pos.values()) + 1.3)
        ax.axis("off")
        st.panel_label(ax, "a" if key == "A" else "b", f"{net['name']}: {len(nodes)} nodes, {len(pipes)} pipes, tree as modelled", y=1.03)
    handles = [Line2D([0], [0], marker="o", color="none", markerfacecolor=st.REF, markeredgecolor=st.REF, markersize=7, label="consumer, symbol area scales with annual heat"),
               Line2D([0], [0], marker="o", color="none", markerfacecolor=st.INK_SOFT, markeredgecolor=st.INK_SOFT, markersize=3, label="junction"),
               Line2D([0], [0], marker="s", color="none", markerfacecolor=st.INK_SOFT, markeredgecolor=st.INK_SOFT, markersize=5.5, label="node with generators (labelled)"),
               Line2D([0], [0], marker="o", color="none", markerfacecolor="none", markeredgecolor=st.STORAGE, markeredgewidth=1.6, markersize=9, label="hub, site of the hub TES"),
               Line2D([0], [0], marker="o", color="none", markerfacecolor="none", markeredgecolor=st.HP, markeredgewidth=1.6, markersize=9, label="heat-pump site (alternative store site)"),
               Line2D([0], [0], color=st.REF, linewidth=3.7, label="pipe, line width scales with diameter"),
               Line2D([0], [0], color=st.WORSE, linewidth=3.7, label="feed line (WI, BCHP, GT), mass-flow limit binds")]
    fig.legend(handles=handles, loc="lower center", ncol=3, handlelength=1.6, frameon=False, bbox_to_anchor=(0.5, 0.0), columnspacing=1.8, labelspacing=0.45)
    paths = st.save_figure(fig, 2, "networks")
    return family, paths, fd.write()


if __name__ == "__main__":
    fam, paths, csv = build()
    print(f"font {fam}: {len(paths)} files, data {csv.name}")
