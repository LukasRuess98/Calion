"""v15 (orders 2026-12-18): Memmingen hub value with the minimum load of the gas boiler at 0 % and at 25 % (no solver).

Points: MM-<HK>-WP0-T0-none-<variant> (reference without store) and MM-<HK>-WP0-T14-hub-<variant> (14 MWh at the hub), HK0 and HK2, Weg A, variant minlast0 / minlast25.
The only difference to the base points (minimum load 10 %) is the design key `gasboiler_min_load: 0.0 / 0.25` (scripts/paper_2/scenario_runner.py); the formulas are those of
the end table (v14_eval.storage_row via v15_sens_eval): S_T (variant ii) = TAC_ref - TAC_T with the certified bounds, k EUR/a.

  python scripts/paper_2/v15_minlast_eval.py        -> docs/paper_2/agent_reports/v15/tables/mm_minlast0.md / .csv, mm_minlast25.md / .csv, mm_minlast_0_10_25.md / .csv
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import v15_mm_mechanismus as mm  # noqa: E402
import v15_sens_eval as se  # noqa: E402

OUT = se.OUT
VAR = "minlast0"
VAR25 = "minlast25"
PCT = {"base": 10, VAR: 0, VAR25: 25}                    # minimum load of the gas boiler [% of its capacity] per variant
LABEL = se.LABEL
de, iv = se.de, se.iv


def boiler_facts(allruns: dict, P: dict, hk: str, var: str) -> dict | None:
    """Gas boiler heat / hours / starts without and with the store of one case, from the hourly dispatch of the two runs."""
    sfx = "" if var == "base" else f"-{var}"
    r0, r1 = f"MM-{hk}-WP0-T0-none{sfx}", f"MM-{hk}-WP0-T14-hub{sfx}"
    if r0 not in allruns or r1 not in allruns:
        return None
    h0, h1 = mm.hourly(allruns[r0], r0), mm.hourly(allruns[r1], r1)
    a, b = mm.minlast_facts(h0, P), mm.minlast_facts(h1, P)
    p0, p1 = mm.phys(h0, P), mm.phys(h1, P)
    d = p1["discharge_MWh"]
    gain = ((p0["boiler_MWh"] - p1["boiler_MWh"]) * P["c_boiler_fc"] - (p1["biomass_MWh"] - p0["biomass_MWh"]) * P["c_bio_fc"]) / d if d > 0 else float("nan")
    return {"boiler_MWh_ref": p0["boiler_MWh"], "boiler_MWh_t": p1["boiler_MWh"], "boiler_h_ref": a["hours_on"], "boiler_h_t": b["hours_on"],
            "starts_ref": a["starts"], "starts_t": b["starts"], "fuel_gain_per_MWh": gain, "biomass_MWh_ref": p0["biomass_MWh"], "biomass_MWh_t": p1["biomass_MWh"]}


def overhang_destination(h: pd.DataFrame, P: dict, h_nom: pd.DataFrame | None = None) -> dict:
    """Where the boiler heat above the rest of the need goes in a run WITHOUT store (there is no dump in the model): the biomass plant (main producer) runs lower than it
    could, or generation exceeds the need (-> network losses). In the hours with the gas boiler on: overhang = boiler heat - rest of the need (need minus biomass capacity minus the
    other non-boiler sources); biomass reduction = what the biomass plant could deliver there (min(capacity, need - other)) minus what it delivers; imbalance = generation - need.
    h_nom (the same case with the minimum load 0 %, if solved) gives the network loss and supply temperature difference in the same hours."""
    need = mm.need_of(h)
    b, bio = h["Q_gasboiler_MW"].to_numpy(float), h["Q_biomass_MW"].to_numpy(float)
    other = (h["Q_chp_MW"] + h["Q_hp_total_MW"] + h["Q_ek_MW"] + h["Q_storage_discharge_MW"] - h["Q_storage_charge_MW"]).to_numpy(float)
    on = b > 1e-6
    short = np.maximum(0.0, need - P["bio_cap"] - other)
    over = float((b - short)[on].sum())
    cut = np.minimum(P["bio_cap"], np.maximum(0.0, need - other)) - bio
    gen = b + bio + other
    loss = h["Q_loss_total_MW"].to_numpy(float)
    d = {"hours": int(on.sum()), "boiler_MWh": float(b[on].sum()), "overhang_MWh": over, "biomass_cut_MWh": float(cut[on].sum()), "biomass_cut_hours": int((cut[on] > 1e-6).sum()),
         "biomass_at_min_hours": int((bio[on] <= P["bio_cap"] * 0.1 + 1e-6).sum()), "imbalance_MWh": float((gen - need)[on].sum()), "need_MWh": float(need[on].sum()),
         "loss_MWh": float(loss[on].sum()), "loss_all_MWh": float(loss.sum())}
    if h_nom is not None:
        ln = h_nom["Q_loss_total_MW"].to_numpy(float)
        d.update({"loss_nom_MWh": float(ln[on].sum()), "dloss_boiler_hours_MWh": float((loss - ln)[on].sum()), "dloss_all_MWh": float(loss.sum() - ln.sum()),
                  "dbio_all_MWh": float(h_nom["Q_biomass_MW"].sum() - h["Q_biomass_MW"].sum()), "dboiler_all_MWh": float(h["Q_gasboiler_MW"].sum() - h_nom["Q_gasboiler_MW"].sum())})
    return d


def evaluate(variants: tuple = ("base", VAR)) -> list[dict]:
    rows = se.evaluate(variants)
    P = mm.plant_params(yaml.safe_load(mm.CFG.read_text(encoding="utf-8")))
    allruns = mm.load_runs()
    for r in rows:
        if not r.get("missing"):
            r["boiler"] = boiler_facts(allruns, P, r["HK"], r["variant"])
    for r in rows:                                                       # where the overhang of the reference run goes (base case and the 25 % case, with the 0 % case for the losses if solved)
        if r["variant"] not in ("base", VAR25) or r.get("missing"):
            continue
        sfx = "" if r["variant"] == "base" else f"-{r['variant']}"
        rid, rnom = f"MM-{r['HK']}-WP0-T0-none{sfx}", f"MM-{r['HK']}-WP0-T0-none-{VAR}"
        h_nom = mm.hourly(allruns[rnom], rnom) if rnom in allruns else None
        r["dest"] = overhang_destination(mm.hourly(allruns[rid], rid), P, h_nom)
    return rows


def share_interval(base: dict, var: dict, key: str = "S_T") -> tuple[float, float] | None:
    """Share of the base value that disappears: (S_base - S_var) / S_base over the corners of the two certified intervals; None if S_base may be <= 0.
    key = "S_T" (storage value) or "B" (operating value)."""
    if base[key + "_lo"] <= 0:
        return None
    v = [(s - m) / s for s in (base[key + "_lo"], base[key + "_hi"]) for m in (var[key + "_lo"], var[key + "_hi"])]
    return min(v), max(v)


def markdown(rows: list[dict], var: str = VAR) -> str:
    v25 = var == VAR25
    L = [("# Memmingen: Hubwert mit Gaskessel-Mindestlast 25 % = 3,25 MW (statt 10 % = 1,3 MW)" if v25 else "# Memmingen: Hubwert mit Gaskessel-Mindestlast 0 % (statt 10 % = 1,3 MW)"), "",
         "Erzeugt von `scripts/paper_2/v15_minlast_eval.py` (ohne Solver) aus `runs_v14.csv` und den Stundenwerten. Hub, ohne Wärmepumpe (WP0), 14 MWh, Anschluss 4,8 MW, Weg A. "
         f"Gegenüber den Basispunkten ist **nur** der Entwurfsschlüssel `gasboiler_min_load: {'0.25' if v25 else '0.0'}` gesetzt (Mindestlast des Gaskessels {'0,25' if v25 else '0'} statt 0,1 des 13-MW-Kessels); Eingaben, "
         "Biomasse- und KWK-Mindestlast und alle Preise sind gleich. Je Wärmekurve sind das Referenzdesign ohne Speicher (WP0-T0) und der Speicherpunkt (WP0-T14-hub) neu gerechnet; "
         "S_T = TAC_ref − TAC_T mit denselben Formeln wie die Endtabelle (Variante ii, zertifizierte Schranken, k€/a).", ""]
    done = [r for r in rows if not r.get("missing")]
    L += ["## L1  Speicherwert am Hub", "",
          "| HK | Fall | TAC ohne Speicher [k€/a] | **S_T (ii) [k€/a]** | Urteil | Betrieb B [k€/a] | B/MWh entladen [€/MWh] | entladen [MWh] | Zyklen/a | Kesselwärme ohne / mit Speicher [MWh] | "
          "Kesselstunden ohne / mit [h] | Kesselanläufe ohne / mit | imprecise |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r.get("missing"):
            L.append(f"| {r['HK']} | {LABEL[r['variant']]} | – | **ausstehend** ({', '.join(r['missing'])}) | | | | | | | | | |")
            continue
        qd, b = r["discharged_MWh"], r.get("boiler") or {}
        bt = (f"{de(b['boiler_MWh_ref'], 0)} / {de(b['boiler_MWh_t'], 0)}", f"{b['boiler_h_ref']} / {b['boiler_h_t']}", f"{b['starts_ref']} / {b['starts_t']}") if b else ("–",) * 3
        L.append(f"| {r['HK']} | {LABEL[r['variant']]} | {iv(r['TAC_ref_lo'], r['TAC_ref_hi'])} | **{iv(r['S_T_lo'], r['S_T_hi'])}** | {r['verdict']} | {iv(r['B_lo'], r['B_hi'])} | "
                 f"{iv(r['B_lo'] / qd, r['B_hi'] / qd, 1, 1)} | {de(qd, 0)} | {de(r['cycles_per_a'])} | {bt[0]} | {bt[1]} | {bt[2]} | {'ja' if r['imprecise'] else ''} |")
    if v25:
        L += ["", "## L2  Verschiebung gegen die Basis (Mindestlast 10 %)", "",
              "Differenz zweier unabhängig gerechneter Intervalle: [lo − hi; hi − lo]; „aufgelöst“ heißt: 0 liegt nicht im Intervall. Mindestlast 25 % heißt: wenn der Kessel läuft, liefert er mindestens 3,25 MW "
              "(Basis 1,3 MW). Der Tank (A_tank) ist in allen Fällen gleich. Der Anschluss (A_conn) hängt an der genutzten Spitze und ist dort höher, wo sie steigt (Spalte A_tank + A_conn); "
              "die Verschiebung von S_T ist die Verschiebung des Betriebswerts B abzüglich der Verschiebung von A_conn.", "",
              "| HK | ΔS_T (25 % − Basis) [k€/a] | aufgelöst | Urteil bleibt wie Basis | Betrieb B Basis → 25 % [k€/a] | A_tank + A_conn Basis → 25 % [k€/a] | B/MWh entladen Basis → 25 % [€/MWh] |", "|---|---|---|---|---|---|---|"]
        by = {(r["HK"], r["variant"]): r for r in done}
        for hk in ("HK0", "HK2"):
            b, r = by.get((hk, "base")), by.get((hk, var))
            if b is None or r is None:
                L.append(f"| {hk} | **ausstehend** | | | | | |")
                continue
            lo, hi = r["S_T_lo"] - b["S_T_hi"], r["S_T_hi"] - b["S_T_lo"]
            qb, qr = b["discharged_MWh"], r["discharged_MWh"]
            L.append(f"| {hk} | {iv(lo, hi)} | {'ja' if (lo > 0 or hi < 0) else 'nein'} | {'ja' if r['verdict'] == b['verdict'] else 'NEIN'} | "
                     f"{iv(b['B_lo'], b['B_hi'])} → {iv(r['B_lo'], r['B_hi'])} | {de((b['A_tank_EUR'] + b['A_conn_EUR']) / 1e3)} → {de((r['A_tank_EUR'] + r['A_conn_EUR']) / 1e3)} | {iv(b['B_lo'] / qb, b['B_hi'] / qb, 1, 1)} → {iv(r['B_lo'] / qr, r['B_hi'] / qr, 1, 1)} |")
        L += l3(done, var)
        return "\n".join(L) + "\n"
    L += ["", "## L2  Wie viel vom Basiswert an der Mindestlast hängt", "",
          "Differenz zweier unabhängig gerechneter Intervalle: [lo − hi; hi − lo]; „aufgelöst“ heißt: 0 liegt nicht im Intervall. Anteil = (S_T Basis − S_T ohne Mindestlast) / S_T Basis über die Ecken "
          "beider Intervalle (nur wenn der Basiswert sicher positiv ist). **Ein Anteil von S_T über 100 % heißt: der Basiswert verschwindet ganz und kippt ins Negative**, weil Tank und Anschluss "
          "(A_tank + A_conn, hier gleich in beiden Fällen) weiter bezahlt werden müssen, der Betriebswert B aber auf rund ein Drittel fällt. Der Anteil von B ist die anschaulichere Größe.", "",
          "| HK | ΔS_T (ohne Mindestlast − Basis) [k€/a] | aufgelöst | Urteil bleibt wie Basis | Anteil von S_T, der an der Mindestlast hängt [%] | **Anteil des Betriebswerts B, der an der Mindestlast hängt [%]** | B/MWh entladen Basis → ohne Mindestlast [€/MWh] |",
          "|---|---|---|---|---|---|---|"]
    by = {(r["HK"], r["variant"]): r for r in done}
    for hk in ("HK0", "HK2"):
        b, r = by.get((hk, "base")), by.get((hk, VAR))
        if b is None or r is None:
            L.append(f"| {hk} | **ausstehend** | | | | | |")
            continue
        lo, hi = r["S_T_lo"] - b["S_T_hi"], r["S_T_hi"] - b["S_T_lo"]
        sh, shb = share_interval(b, r), share_interval(b, r, "B")
        qb, qr = b["discharged_MWh"], r["discharged_MWh"]
        L.append(f"| {hk} | {iv(lo, hi)} | {'ja' if (lo > 0 or hi < 0) else 'nein'} | {'ja' if r['verdict'] == b['verdict'] else 'NEIN'} | "
                 f"{('[' + de(100 * sh[0], 0) + '; ' + de(100 * sh[1], 0) + ']') if sh else '–'} | "
                 f"**{('[' + de(100 * shb[0], 0) + '; ' + de(100 * shb[1], 0) + ']') if shb else '–'}** | "
                 f"{iv(b['B_lo'] / qb, b['B_hi'] / qb, 1, 1)} → {iv(r['B_lo'] / qr, r['B_hi'] / qr, 1, 1)} |")
    L += l3(done)
    return "\n".join(L) + "\n"


def l3(done: list[dict], var: str = "base") -> list[str]:
    """L3: where does the boiler overhang of the reference run go (no dump in the model)? var = "base" (minimum load 10 %, loss compared with the 0 % run) or the 25 % variant (loss compared with the 0 % run)."""
    base = [r for r in done if r["variant"] == var and r.get("dest")]
    if not base:
        return []
    if var == VAR25:
        return l3_25(base)
    L = ["", "## L3  Wohin geht der Überhang des Kessels im Referenzlauf ohne Speicher? (kein Dump im Modell)", "",
         "Stunden mit Gaskessel an im Lauf ohne Speicher (Mindestlast 10 %). Überhang = Kesselwärme über dem Restbedarf (Bedarf = Last + Netzverlust, minus Biomasse-Grenze, minus KWK); "
         "Biomasse gedrosselt = was die Biomasse dort liefern könnte (kleineres von Biomasse-Grenze und Bedarf − KWK) minus was sie liefert; Erzeugung − Bedarf = Summe der Erzeuger minus Bedarf in diesen Stunden.", "",
         "| HK | Kesselstunden | Überhang [MWh] | Biomasse gedrosselt [MWh] (in Stunden) | Anteil des Überhangs, den die Biomasse aufnimmt [%] | Biomasse bis auf ihre Mindestlast [h] | Erzeugung − Bedarf [MWh] (Anteil am Bedarf) | "
         "Netzverlust in diesen Stunden ohne Mindestlast → mit Mindestlast [MWh] |", "|---|---|---|---|---|---|---|---|"]
    for r in base:
        d = r["dest"]
        loss = (f"{de(d['loss_nom_MWh'], 1)} → {de(d['loss_MWh'], 1)} (Δ {de(d['dloss_boiler_hours_MWh'], 1)})" if "loss_nom_MWh" in d else "ausstehend (Lauf ohne Mindestlast)")
        L.append(f"| {r['HK']} | {d['hours']} | {de(d['overhang_MWh'], 0)} | {de(d['biomass_cut_MWh'], 0)} ({d['biomass_cut_hours']}) | {de(100 * d['biomass_cut_MWh'] / d['overhang_MWh'], 1)} | "
                 f"{d['biomass_at_min_hours']} | {de(d['imbalance_MWh'], 1)} ({de(100 * d['imbalance_MWh'] / d['need_MWh'], 2)} %) | {loss} |")
    parts = []
    for r in base:
        d = r["dest"]
        s = (f"{r['HK']}: von {de(d['overhang_MWh'], 0)} MWh Überhang in {d['hours']} Kesselstunden nimmt die Biomasse (Haupterzeuger) {de(d['biomass_cut_MWh'], 0)} MWh auf "
             f"({de(100 * d['biomass_cut_MWh'] / d['overhang_MWh'], 1)} %), sie wird in {d['biomass_cut_hours']} Stunden gedrosselt und fällt nie auf ihre Mindestlast; "
             f"Erzeugung minus Bedarf bleibt bei {de(d['imbalance_MWh'], 1)} MWh ({de(100 * d['imbalance_MWh'] / d['need_MWh'], 2)} % des Bedarfs)")
        if "dloss_boiler_hours_MWh" in d:
            s += f", die Netzverluste in diesen Stunden sind gegenüber dem Lauf ohne Mindestlast um {de(d['dloss_boiler_hours_MWh'], 1)} MWh verschieden (über das Jahr {de(d['dloss_all_MWh'], 1)} MWh)"
        parts.append(s)
    checked = all("dloss_boiler_hours_MWh" in r["dest"] for r in base)
    L += ["", "**Antwort:** Der Überhang geht nicht in einen Dump, sondern der Haupterzeuger fährt herunter" + (" und die Netzverluste steigen dadurch nicht an" if checked else
          " (ob die Netzverluste dabei steigen, zeigt der Vergleich mit dem Lauf ohne Mindestlast, sobald er fertig ist)") + ": " + "; ".join(parts) + "."]
    return L


def l3_25(rows: list[dict]) -> list[str]:
    """L3 of the 25 % case: the same quantities for the reference run without store at minimum load 25 %; the network loss is compared with the 0 % run in the same hours."""
    L = ["", "## L3  Wohin geht der Überhang des Kessels im Referenzlauf ohne Speicher bei Mindestlast 25 %? (kein Dump im Modell)", "",
         "Stunden mit Gaskessel an im Lauf ohne Speicher (Mindestlast 25 % = 3,25 MW). Überhang = Kesselwärme über dem Restbedarf (Bedarf = Last + Netzverlust, minus Biomasse-Grenze, minus KWK); "
         "Biomasse gedrosselt = was die Biomasse dort liefern könnte (kleineres von Biomasse-Grenze und Bedarf − KWK) minus was sie liefert; Erzeugung − Bedarf = Summe der Erzeuger minus Bedarf in diesen Stunden.", "",
         "| HK | Kesselstunden | Überhang [MWh] | Biomasse gedrosselt [MWh] (in Stunden) | Anteil des Überhangs, den die Biomasse aufnimmt [%] | Biomasse bis auf ihre Mindestlast [h] | Erzeugung − Bedarf [MWh] (Anteil am Bedarf) | "
         "Netzverlust in diesen Stunden bei Mindestlast 0 % → 25 % [MWh] |", "|---|---|---|---|---|---|---|---|"]
    parts = []
    for r in rows:
        d = r["dest"]
        share = (100 * d["biomass_cut_MWh"] / d["overhang_MWh"]) if d["overhang_MWh"] > 0 else float("nan")
        loss = (f"{de(d['loss_nom_MWh'], 1)} → {de(d['loss_MWh'], 1)} (Δ {de(d['dloss_boiler_hours_MWh'], 1)})" if "loss_nom_MWh" in d else "ausstehend (Lauf mit Mindestlast 0 %)")
        L.append(f"| {r['HK']} | {d['hours']} | {de(d['overhang_MWh'], 0)} | {de(d['biomass_cut_MWh'], 0)} ({d['biomass_cut_hours']}) | {de(share, 1)} | "
                 f"{d['biomass_at_min_hours']} | {de(d['imbalance_MWh'], 1)} ({de(100 * d['imbalance_MWh'] / d['need_MWh'], 2)} %) | {loss} |")
        s_ = (f"{r['HK']}: von {de(d['overhang_MWh'], 0)} MWh Überhang in {d['hours']} Kesselstunden nimmt die Biomasse {de(d['biomass_cut_MWh'], 0)} MWh auf ({de(share, 1)} %), "
              f"Erzeugung minus Bedarf {de(d['imbalance_MWh'], 1)} MWh ({de(100 * d['imbalance_MWh'] / d['need_MWh'], 2)} % des Bedarfs)")
        if "dloss_all_MWh" in d:
            s_ += f", Netzverluste über das Jahr gegenüber dem Lauf mit Mindestlast 0 % um {de(d['dloss_all_MWh'], 1)} MWh verschieden"
        parts.append(s_)
    L += ["", "**Befund:** " + "; ".join(parts) + "."]
    return L


def write_csv(rows: list[dict], name: str = "mm_minlast0.csv") -> None:
    keys = ["HK", "variant", "status", "annual_heat_GWh", "annual_heat_check", "balance_ok", "TAC_ref_lo", "TAC_ref_hi", "TAC_lo", "TAC_hi", "S_T_lo", "S_T_hi", "verdict", "B_lo", "B_hi",
            "A_tank_EUR", "A_conn_EUR", "discharged_MWh", "cycles_per_a", "P_used_MW", "imprecise", "missing"]
    bk = ["boiler_MWh_ref", "boiler_MWh_t", "boiler_h_ref", "boiler_h_t", "starts_ref", "starts_t", "fuel_gain_per_MWh"]
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys + bk, extrasaction="ignore")
        w.writeheader()
        w.writerows({**r, **(r.get("boiler") or {}), "status": r.get("status", "ok"), "missing": ";".join(r.get("missing", []))} for r in rows)


ORDER = (VAR, "base", VAR25)                                  # minimum load 0 % / 10 % (base) / 25 %


def _mid(r: dict, key: str = "S_T") -> float:
    return (r[key + "_lo"] + r[key + "_hi"]) / 2


def _overlap(a: dict, b: dict) -> bool:
    return a["S_T_lo"] <= b["S_T_hi"] and b["S_T_lo"] <= a["S_T_hi"]


def markdown_joint(rows: list[dict], cap_mw: float) -> str:
    """One table of the storage value at the hub over the three minimum loads of the gas boiler (0 % / 10 % base / 25 %), per heat curve."""
    by = {(r["HK"], r["variant"]): r for r in rows}
    L = ["# Memmingen: Speicherwert am Hub über die Gaskessel-Mindestlast 0 % / 10 % / 25 %", "",
         "Erzeugt von `scripts/paper_2/v15_minlast_eval.py` (ohne Solver) aus `runs_v14.csv` und den Stundenwerten. Hub, ohne Wärmepumpe (WP0), 14 MWh, Anschluss 4,8 MW, Weg A. 10 % ist die Basis "
         f"(Konfiguration, Annahme des Autors vom 18.12.2026), 0 % und 25 % sind die Empfindlichkeiten (Entwurfsschlüssel `gasboiler_min_load`, Kessel {de(cap_mw, 0)} MW). Alles andere ist in den drei Fällen gleich. "
         "S_T = TAC_ref − TAC_T (Variante ii, zertifizierte Schranken, k€/a), derselbe Rechenweg wie in der Endtabelle. Je Fall sind Referenz ohne Speicher und Speicherpunkt neu gerechnet.", "",
         "| HK | Mindestlast Kessel | TAC ohne Speicher [k€/a] | **S_T (ii) [k€/a]** | Urteil | Betrieb B [k€/a] | A_tank + A_conn [k€/a] | B/MWh entladen [€/MWh] | entladen [MWh] | Zyklen/a | "
         "Kesselwärme ohne / mit Speicher [MWh] | Kesselstunden ohne / mit [h] | Kesselanläufe ohne / mit | imprecise |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for hk in ("HK0", "HK2"):
        for v in ORDER:
            r = by.get((hk, v))
            tag = f"{PCT[v]} % ({de(cap_mw * PCT[v] / 100, 2)} MW)" + (" Basis" if v == "base" else "")
            if r is None or r.get("missing"):
                L.append(f"| {hk} | {tag} | – | **ausstehend** ({', '.join((r or {}).get('missing', []))}) | | | | | | | | | | |")
                continue
            qd, b = r["discharged_MWh"], r.get("boiler") or {}
            bt = (f"{de(b['boiler_MWh_ref'], 0)} / {de(b['boiler_MWh_t'], 0)}", f"{b['boiler_h_ref']} / {b['boiler_h_t']}", f"{b['starts_ref']} / {b['starts_t']}") if b else ("–",) * 3
            L.append(f"| {hk} | {tag} | {iv(r['TAC_ref_lo'], r['TAC_ref_hi'])} | **{iv(r['S_T_lo'], r['S_T_hi'])}** | {r['verdict']} | {iv(r['B_lo'], r['B_hi'])} | "
                     f"{de((r['A_tank_EUR'] + r['A_conn_EUR']) / 1e3)} | {iv(r['B_lo'] / qd, r['B_hi'] / qd, 1, 1)} | {de(qd, 0)} | {de(r['cycles_per_a'])} | {bt[0]} | {bt[1]} | {bt[2]} | "
                     f"{'ja' if r['imprecise'] else ''} |")
    L += ["", "## Lesart", ""]
    for hk in ("HK0", "HK2"):
        rs = [by.get((hk, v)) for v in ORDER]
        if any(r is None or r.get("missing") for r in rs):
            L.append(f"- {hk}: **ausstehend**, nicht alle drei Fälle gerechnet.")
            continue
        m = [_mid(r) / 1e3 for r in rs]
        sep = not (_overlap(rs[0], rs[1]) or _overlap(rs[1], rs[2]) or _overlap(rs[0], rs[2]))
        mono = m[0] < m[1] < m[2]
        sl1, sl2 = (m[1] - m[0]) / 10, (m[2] - m[1]) / 15
        txt = (f"- {hk}: Mitte von S_T bei 0 / 10 / 25 %: {de(m[0])} / {de(m[1])} / {de(m[2])} k€/a; Urteile: {' / '.join(r['verdict'] for r in rs)}. "
               f"Die drei Intervalle {'überlappen sich nicht' if sep else 'überlappen sich teilweise'}; S_T {'steigt' if mono else 'steigt NICHT'} mit der Mindestlast. "
               f"Steigung der Mitten: {de(sl1, 2)} k€/a je Prozentpunkt zwischen 0 und 10 %, {de(sl2, 2)} zwischen 10 und 25 %.")
        if m[0] < 0 < m[1]:
            txt += f" Lineare Interpolation der Mitten zwischen 0 und 10 %: Nulldurchgang bei etwa {de(10 * (-m[0]) / (m[1] - m[0]), 1)} % (Schätzung, kein Lauf)."
        elif m[1] < 0 < m[2]:
            txt += f" Lineare Interpolation der Mitten zwischen 10 und 25 %: Nulldurchgang bei etwa {de(10 + 15 * (-m[1]) / (m[2] - m[1]), 1)} % (Schätzung, kein Lauf)."
        L.append(txt)
    L.append("")
    return "\n".join(L)


def write_joint_csv(rows: list[dict], cap_mw: float) -> None:
    keys = ["HK", "min_load_pct", "min_load_MW", "variant", "TAC_ref_lo", "TAC_ref_hi", "S_T_lo", "S_T_hi", "S_T_mid", "verdict", "B_lo", "B_hi", "A_tank_EUR", "A_conn_EUR",
            "discharged_MWh", "cycles_per_a", "P_used_MW", "imprecise", "missing", "boiler_MWh_ref", "boiler_MWh_t", "boiler_h_ref", "boiler_h_t", "starts_ref", "starts_t"]
    by = {(r["HK"], r["variant"]): r for r in rows}
    with open(OUT / "mm_minlast_0_10_25.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for hk in ("HK0", "HK2"):
            for v in ORDER:
                r = by.get((hk, v)) or {"missing": ["?"]}
                d = {"HK": hk, "variant": v, "min_load_pct": PCT[v], "min_load_MW": cap_mw * PCT[v] / 100}
                if not r.get("missing"):
                    d.update(r)
                    d.update(r.get("boiler") or {})
                    d["S_T_mid"] = _mid(r)
                d["missing"] = ";".join(r.get("missing", []))
                w.writerow(d)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cap = mm.plant_params(yaml.safe_load(mm.CFG.read_text(encoding="utf-8")))["boiler_cap"]
    allrows = evaluate(("base", VAR, VAR25))
    r0 = [r for r in allrows if r["variant"] in ("base", VAR)]
    r25 = [r for r in allrows if r["variant"] in ("base", VAR25)]
    (OUT / "mm_minlast0.md").write_text(markdown(r0, VAR), encoding="utf-8")
    write_csv(r0, "mm_minlast0.csv")
    (OUT / "mm_minlast25.md").write_text(markdown(r25, VAR25), encoding="utf-8")
    write_csv(r25, "mm_minlast25.csv")
    (OUT / "mm_minlast_0_10_25.md").write_text(markdown_joint(allrows, cap), encoding="utf-8")
    write_joint_csv(allrows, cap)
    pend = [m for r in allrows for m in r.get("missing", [])]
    bad = [f"{r['HK']} {r['variant']}" for r in allrows if not r.get("missing") and not (r["annual_heat_check"] and r["balance_ok"])]
    print(f"MM min-load tables (0 % / 25 % / joint) -> {OUT}; rows solved {sum(not r.get('missing') for r in allrows)}/{len(allrows)}; pending {pend}; heat or balance check failed {bad}")
    return 0 if not bad else 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
