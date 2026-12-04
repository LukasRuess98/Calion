"""
Airport (AEM) – Feinnetz aus dem GIS (GeoPackage) ableiten.

Was das Skript macht (in Worten):
  1. Liest die Leitungen aus dem GeoPackage (e-con GIS, EPSG:25832).
     Vorlauf-Einzelrohr (ID_ART 1) und Doppelrohr (ID_ART 6) bilden die "Trasse".
     Rücklauf-Einzelrohre (ID_ART 2) liegen parallel und werden nur zum Auffüllen
     fehlender Nennweiten genutzt.
  2. Baut daraus einen Graphen: Leitungsenden, die näher als 2,5 m an einer anderen
     Leitung liegen, werden dort angeschlossen (T-Stücke).
  3. Überbrückt zwei kleine GIS-Lücken (Gebäude 31a/32A/Simulator; Kolbhalle/Alte Turnhalle).
  4. Setzt die Heizzentrale (Knoten HZ) und je einen Abgang pro Strang (West, Ost, Süd, Nord).
  5. Hängt die Übergabestationen (Punkte aus den GeoPDFs) an den nächsten Netzknoten.
  6. Fasst Leitungsstücke ohne Abzweig mit gleicher DN/gleichem Rohrtyp zusammen.
  7. Berechnet je Leitung Wärmeverlustkoeffizienten (EN 13941-Ansatz) und Wasserinhalt.

Benötigt: pandas, numpy, shapely>=2, scipy, networkx
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from shapely import wkb
from shapely.geometry import LineString, Point
from shapely.ops import substring
from shapely.strtree import STRtree

TOL_ATTACH_M = 2.5          # Leitungsende -> andere Leitung: gilt als verbunden
PLANT_XY = (591490.0, 5315735.8)   # Mittel der 4 "Netzausgang"-Punkte im GeoPDF Nord

# Stahlrohr-Außendurchmesser [mm] nach DN (EN 10220 / KMR üblich)
STEEL_OD_MM = {20: 26.9, 25: 33.7, 32: 42.4, 40: 48.3, 50: 60.3, 65: 76.1, 80: 88.9,
               100: 114.3, 125: 139.7, 150: 168.3, 200: 219.1, 250: 273.0}
# Mantelrohr-Außendurchmesser [mm], Dämmserie 1x verstärkt (Fallback, wenn GIS leer)
CASING_ER_MM = {25: 110, 32: 125, 40: 125, 50: 140, 65: 160, 80: 180, 100: 225, 125: 250,
                150: 280, 200: 355}
CASING_DR_MM = {25: 160, 32: 180, 40: 180, 50: 225, 65: 250, 80: 280, 100: 355, 125: 450,
                150: 500}

LAMBDA_PUR = 0.027      # W/(m K) PUR-Dämmung (gealtert)
LAMBDA_SOIL = 1.5       # W/(m K) Erdreich (feucht, typ.)
COVER_M = 0.8           # Überdeckung bis Mantelrohr-Oberkante
ER_GAP_M = 0.15         # Abstand zwischen den Mantelrohren bei Einzelrohr-Paar


# --------------------------------------------------------------------------- GIS lesen
def read_gpkg(path: str | Path) -> pd.DataFrame:
    """GeoPackage direkt per SQLite lesen (die Datei ist für GDAL/pyogrio formal defekt)."""
    con = sqlite3.connect(str(path))
    table = con.execute("select table_name from gpkg_contents").fetchone()[0]
    gcol = con.execute("select column_name from gpkg_geometry_columns").fetchone()[0]
    df = pd.read_sql(f'select * from "{table}"', con)

    def decode(blob):
        env = (blob[3] >> 1) & 7
        skip = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[env]
        g = wkb.loads(bytes(blob[8 + skip:]))
        return LineString([c[:2] for c in g.coords])

    df["geom"] = df[gcol].apply(decode)
    return df.drop(columns=[gcol])


def fill_dn(df: pd.DataFrame) -> pd.DataFrame:
    """Fehlende DN der Vorlaufleitungen aus dem parallelen Rücklauf übernehmen."""
    df = df.copy()
    df["dn_source"] = np.where(df.DN_INNEN.notna(), "gis", None)
    rl = df[(df.ID_ART == 2) & df.DN_INNEN.notna()]
    tree = STRtree(list(rl.geom))
    for i, r in df[(df.ID_ART.isin([1, 6])) & df.DN_INNEN.isna()].iterrows():
        buf = r.geom.buffer(3.0)
        best = None
        for j in tree.query(buf):
            q = rl.iloc[j]
            ov = q.geom.intersection(buf).length
            if ov > 0.5 * min(r.geom.length, q.geom.length) and (best is None or ov > best[0]):
                best = (ov, q.DN_INNEN, q.DN_AUSSEN)
        if best:
            df.at[i, "DN_INNEN"] = best[1]
            if pd.isna(df.at[i, "DN_AUSSEN"]):
                df.at[i, "DN_AUSSEN"] = best[2]
            df.at[i, "dn_source"] = "parallel_ruecklauf"
    return df


# --------------------------------------------------------------------------- Graph
def build_graph(df: pd.DataFrame) -> nx.MultiGraph:
    sub = df[df.ID_ART.isin([1, 6])].reset_index(drop=True)
    lines = list(sub.geom)
    tree = STRtree(lines)
    cuts = {i: set() for i in range(len(lines))}
    for i, line in enumerate(lines):
        for end in (Point(line.coords[0]), Point(line.coords[-1])):
            for j in tree.query(end.buffer(TOL_ATTACH_M)):
                if j == i:
                    continue
                lj = lines[j]
                if lj.distance(end) <= TOL_ATTACH_M:
                    s = lj.project(end)
                    if 0.5 < s < lj.length - 0.5:
                        cuts[j].add(round(s, 2))
    pieces = []
    for i, line in enumerate(lines):
        stations = [0.0] + sorted(cuts[i]) + [line.length]
        for a, b in zip(stations, stations[1:]):
            if b - a > 0.05:
                pieces.append((i, substring(line, a, b)))
    pts = np.array([c for _, g in pieces for c in (g.coords[0], g.coords[-1])])
    lab = fcluster(linkage(pts, "single"), TOL_ATTACH_M, "distance")
    G = nx.MultiGraph()
    xy = {}
    for k in range(len(pts)):
        xy.setdefault(int(lab[k]), []).append(pts[k])
    for k, (i, g) in enumerate(pieces):
        a, b = int(lab[2 * k]), int(lab[2 * k + 1])
        if a == b:
            continue
        r = sub.iloc[i]
        G.add_edge(a, b, length=g.length, geom=g, fid=int(r.fid),
                   pipe_type="DR" if r.ID_ART == 6 else "ER",
                   function="hausanschluss" if r.ID_FUNKTION == 3 else "hauptleitung",
                   dn=None if pd.isna(r.DN_INNEN) else int(r.DN_INNEN),
                   casing_mm=None if pd.isna(r.DN_AUSSEN) else float(r.DN_AUSSEN),
                   year=None if pd.isna(r.EINBAUJAHR) else int(r.EINBAUJAHR),
                   dn_source=r.dn_source)
    for n in G.nodes:
        G.nodes[n]["xy"] = np.mean(xy[n], axis=0)
    return G


def nearest_pair(G, a, b):
    return min((np.linalg.norm(G.nodes[n]["xy"] - G.nodes[m]["xy"]), n, m) for n in a for m in b)


def add_bridge(G, n, m, note):
    d = float(np.linalg.norm(G.nodes[n]["xy"] - G.nodes[m]["xy"]))
    G.add_edge(n, m, length=max(d, 1.0), geom=LineString([G.nodes[n]["xy"], G.nodes[m]["xy"]]),
               fid=None, pipe_type="DR", function="hausanschluss", dn=None, casing_mm=None,
               year=None, dn_source="luecke_geschlossen", note=note)


# --------------------------------------------------------------------------- Wärmeverlust
def u_values(dn: int, pipe_type: str, casing_mm: float | None):
    """Linearer Wärmeverlustkoeffizient je Trassenmeter (EN 13941 / Wallentén).

    Rückgabe: (U_vl, U_rl) in W/(m K), so dass
      q_VL = U_vl*(T_VL - T_E) - U_x*(T_RL - T_E) ≈ ...
    Vereinfachung: es werden die "symmetrischen" Koeffizienten je Rohr zurückgegeben,
    d. h. Q_Trasse = U_pipe * [(T_VL - T_E) + (T_RL - T_E)] * L.
    """
    d_o = STEEL_OD_MM.get(dn, 60.3) / 1000
    if pipe_type == "ER":
        D_c = (casing_mm or CASING_ER_MM.get(dn, 225)) / 1000
        H = COVER_M + D_c / 2
        C = D_c + ER_GAP_M
        R_i = np.log(D_c / d_o) / (2 * np.pi * LAMBDA_PUR)
        R_s = np.log(4 * H / D_c) / (2 * np.pi * LAMBDA_SOIL)
        R_h = np.log(np.sqrt(1 + (2 * H / C) ** 2)) / (2 * np.pi * LAMBDA_SOIL)
        U1 = (R_s + R_i) / ((R_s + R_i) ** 2 - R_h ** 2)
        U2 = R_h / ((R_s + R_i) ** 2 - R_h ** 2)
        return float(U1 - U2)
    # Doppelrohr (Twin), symmetrischer Anteil nach Wallentén
    D_c = (casing_mm or CASING_DR_MM.get(dn, 355)) / 1000
    H = COVER_M + D_c / 2
    E = D_c / 4                      # halber Achsabstand der Mediumrohre
    sigma = (LAMBDA_PUR - LAMBDA_SOIL) / (LAMBDA_PUR + LAMBDA_SOIL)
    h_s = (2 * LAMBDA_PUR / LAMBDA_SOIL * np.log(4 * H / D_c)
           + np.log(D_c ** 2 / (2 * E * d_o))
           + sigma * np.log(D_c ** 4 / (D_c ** 4 - (2 * E) ** 4)))
    U_sym_total = 4 * np.pi * LAMBDA_PUR / h_s     # für beide Rohre bei (T_VL+T_RL)/2
    return float(U_sym_total / 2)                  # je Rohr


# --------------------------------------------------------------------------- Hauptfunktion
def build_network(gpkg: Path, stations_csv: Path):
    df = fill_dn(read_gpkg(gpkg))
    G = build_graph(df)
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    plant = np.array(PLANT_XY)

    def comp_with(xy):
        n = min(G.nodes, key=lambda k: np.linalg.norm(G.nodes[k]["xy"] - np.array(xy)))
        return next(c for c in comps if n in c)

    st = pd.read_csv(stations_csv)
    west = comp_with(st.loc[st.station_name == "VR Bank 1", ["x", "y"]].values[0])
    sued = comp_with(st.loc[st.station_name == "Fabrino", ["x", "y"]].values[0])
    ostnord = comp_with(st.loc[st.station_name == "Terminal", ["x", "y"]].values[0])
    for c in comps:
        if c in (west, sued, ostnord):
            continue
        _, n, m = nearest_pair(G, c, west)
        add_bridge(G, n, m, "GIS-Lücke zum Strang West geschlossen (Annahme)")

    # --- Heizzentrale und Strangabgänge
    G.add_node("HZ", xy=plant, kind="heizzentrale")

    def closest(c):
        return min(c, key=lambda k: np.linalg.norm(G.nodes[k]["xy"] - plant))

    def outlet(node, strand):
        e = list(G.edges(node, data=True))[0][2] if G.degree(node) else {}
        d = float(np.linalg.norm(G.nodes[node]["xy"] - plant))
        G.add_edge("HZ", node, length=max(d, 1.0), geom=LineString([plant, G.nodes[node]["xy"]]),
                   fid=None, pipe_type=e.get("pipe_type", "DR"), function="hauptleitung",
                   dn=e.get("dn"), casing_mm=e.get("casing_mm"), year=None,
                   dn_source="abgang_heizzentrale", note=f"Abgang Strang {strand}")

    west = nx.node_connected_component(G, next(iter(west)))
    outlet(closest(west), "West")
    outlet(closest(sued), "Süd")
    # Ost und Nord teilen sich im GIS die ersten ~7 m -> am ersten Abzweig trennen
    root = closest(ostnord)
    split = next(iter(G.neighbors(root)))
    first = list(G.edges(root, data=True))[0][2]
    branches = [nb for nb in G.neighbors(split) if nb != root]
    G.remove_node(root)
    for nb in branches:
        data = list(G.get_edge_data(split, nb).values())[0]
        G.remove_edge(split, nb)
        G.add_edge("HZ", nb, **{**data, "length": data["length"] + first["length"],
                                "note": "Abgang Ost/Nord (gemeinsame 7 m im GIS aufgetrennt)"})
    G.remove_node(split) if G.degree(split) == 0 else None

    # --- Strang je Abgang bestimmen (Nord = Ast mit Gebäude 12A)
    T = nx.Graph(G)
    T.remove_node("HZ")
    strand_of = {}
    for nb in G.neighbors("HZ"):
        comp = nx.node_connected_component(T, nb)
        names = set()
        for _, s in st.iterrows():
            n = min(comp, key=lambda k: np.linalg.norm(G.nodes[k]["xy"] - np.array([s.x, s.y])))
            if np.linalg.norm(G.nodes[n]["xy"] - np.array([s.x, s.y])) < 60:
                names.add(s.station_name)
        if "Fabrino" in names:
            s_name = "sued"
        elif "VR Bank 1" in names:
            s_name = "west"
        elif "Gebäude 12A" in names:
            s_name = "nord"
        else:
            s_name = "ost"
        for k in comp:
            strand_of[k] = s_name
    for n in G.nodes:
        G.nodes[n]["strand"] = strand_of.get(n, "hz")

    # --- Stationen anhängen
    st_rows = []
    for _, s in st.iterrows():
        if s.get("is_plant_outlet", False):
            continue
        p = np.array([s.x, s.y])
        cand = [n for n in G.nodes if n != "HZ"]
        n = min(cand, key=lambda k: np.linalg.norm(G.nodes[k]["xy"] - p))
        d = float(np.linalg.norm(G.nodes[n]["xy"] - p))
        attach = n
        if d > 3.0:   # Punkt liegt neben dem Netz -> auf nächste Leitung projizieren
            best = None
            for u, v, k, data in G.edges(keys=True, data=True):
                if "HZ" in (u, v):
                    continue
                dd = data["geom"].distance(Point(p))
                if best is None or dd < best[0]:
                    best = (dd, u, v, k, data)
            dd, u, v, k, data = best
            sproj = data["geom"].project(Point(p))
            if 0.5 < sproj < data["geom"].length - 0.5:
                new = f"T_{s.station_id}"
                g1, g2 = substring(data["geom"], 0, sproj), substring(data["geom"], sproj, data["geom"].length)
                # Orientierung der Geometrie zu u/v prüfen
                if np.linalg.norm(np.array(g1.coords[0]) - G.nodes[u]["xy"]) > np.linalg.norm(np.array(g1.coords[0]) - G.nodes[v]["xy"]):
                    u, v = v, u
                G.remove_edge(u, v, k)
                G.add_node(new, xy=np.array(g1.coords[-1]), strand=G.nodes[u]["strand"])
                G.add_edge(u, new, **{**data, "geom": g1, "length": g1.length})
                G.add_edge(new, v, **{**data, "geom": g2, "length": g2.length})
                attach = new
            else:
                attach = u if sproj <= 0.5 else v
            lat = f"L_{s.station_id}"
            G.add_node(lat, xy=p, strand=G.nodes[attach]["strand"])
            G.add_edge(attach, lat, length=max(dd, 1.0), geom=LineString([G.nodes[attach]["xy"], p]),
                       fid=None, pipe_type="DR", function="hausanschluss", dn=32, casing_mm=None,
                       year=None, dn_source="geschaetzt",
                       note="Hausanschluss im GIS nicht vorhanden – Länge = Abstand Punkt→Leitung, DN32 angenommen")
            attach = lat
            d = 0.0
        G.nodes[attach].setdefault("stations", []).append(s.station_id)
        st_rows.append({**s.to_dict(), "node_raw": attach, "snap_dist_m": round(d, 1),
                        "strand_graph": G.nodes[attach]["strand"]})

    # --- DN-Lücken über Nachbarschaft schließen (vom Abgang aus nach außen)
    D = nx.bfs_tree(nx.Graph(G), "HZ")
    for u, v in nx.bfs_edges(nx.Graph(G), "HZ"):
        for k, data in G.get_edge_data(u, v).items():
            if data["dn"] is None:
                up = [d2["dn"] for p in D.predecessors(u) for d2 in G.get_edge_data(p, u).values() if d2["dn"]]
                if data["function"] == "hausanschluss":
                    data["dn"] = int(min([32] + up)) if up else 32
                else:
                    data["dn"] = int(up[0]) if up else 80
                data["dn_source"] = "abgeleitet_nachbar"

    # Brücken über GIS-Lücken: DN = größte DN der dahinterliegenden Leitungen
    for u, v in nx.bfs_edges(nx.Graph(G), "HZ"):
        for data in G.get_edge_data(u, v).values():
            if (data.get("note") or "").startswith("GIS-Lücke"):
                down = [d2["dn"] for _, w, d2 in G.edges(v, data=True) if w != u and d2["dn"]]
                if down:
                    data["dn"] = int(max(down))
                    data["pipe_type"] = "DR"
                    data["function"] = "hauptleitung"
                    data["dn_source"] = "luecke_geschlossen"

    # --- Zusammenfassen: Knoten mit Grad 2 ohne Station und mit gleichen Eigenschaften
    def key(d):
        return (d["dn"], d["pipe_type"], d["function"])

    changed = True
    while changed:
        changed = False
        for n in list(G.nodes):
            if n == "HZ" or G.degree(n) != 2 or G.nodes[n].get("stations"):
                continue
            (_, a, _, d1), (_, b, _, d2) = list(G.edges(n, keys=True, data=True))
            if a == b or key(d1) != key(d2):
                continue
            merged = {**d1, "length": d1["length"] + d2["length"],
                      "fid": [x for x in (d1.get("fid"), d2.get("fid")) if x is not None],
                      "dn_source": d1["dn_source"] if d1["dn_source"] == d2["dn_source"] else "gemischt"}
            G.remove_node(n)
            G.add_edge(a, b, **merged)
            changed = True

    # --- Knoten benennen
    ren = {"HZ": "HZ"}
    counters = {}
    for n in nx.bfs_tree(nx.Graph(G), "HZ"):
        if n == "HZ":
            continue
        s = G.nodes[n]["strand"]
        counters[s] = counters.get(s, 0) + 1
        ren[n] = f"{s[0].upper()}{counters[s]:03d}"
    G = nx.relabel_nodes(G, ren)
    st_df = pd.DataFrame(st_rows)
    st_df["node"] = st_df.node_raw.map(ren)
    return G, st_df, df


def pipe_table(G):
    rows = []
    D = nx.bfs_tree(nx.Graph(G), "HZ")
    i = 0
    for u, v in D.edges():
        cands = list(G.get_edge_data(u, v).values())
        # Doppelte GIS-Objekte zwischen denselben Knoten (meist Rücklauf als Vorlauf erfasst):
        # nur das Objekt mit der größten DN behalten
        cands.sort(key=lambda d: (d["dn_source"] == "gis", d["dn"] or 0), reverse=True)
        keep = dict(cands[0])
        if len(cands) > 1:
            dropped = [x.get("fid") for x in cands[1:]]
            keep["note"] = ((keep.get("note") or "") + f" Paralleles GIS-Objekt verworfen (fid {dropped}).").strip()
        for data in [keep]:
            i += 1
            dn = int(data["dn"])
            U = u_values(dn, data["pipe_type"], data.get("casing_mm"))
            di = STEEL_OD_MM.get(dn, 60.3) / 1000 - 2 * (0.0036 if dn <= 100 else 0.0045)
            vol = 2 * np.pi / 4 * di ** 2 * data["length"]
            fids = data.get("fid")
            rows.append(dict(
                pipe_id=f"P{i:03d}", from_node=u, to_node=v, strand=G.nodes[v]["strand"],
                length_m=round(data["length"], 1), dn=dn, pipe_type=data["pipe_type"],
                function=data["function"],
                casing_mm=None if data.get("casing_mm") is None else int(data["casing_mm"]),
                inner_diameter_mm=round(di * 1000, 1),
                u_per_pipe_w_mk=round(U, 4),
                ua_w_k=round(2 * U * data["length"], 1),
                water_volume_m3=round(vol, 2),
                year=data.get("year"), dn_source=data["dn_source"],
                gis_fid=fids if isinstance(fids, list) else ([fids] if fids is not None else []),
                note=data.get("note")))
    return pd.DataFrame(rows)
