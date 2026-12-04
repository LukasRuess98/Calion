# Annahmen und offene Fragen – Vor-Ort-Termin AEM

Hier stehen alle Annahmen, die in den Airport-Configs stecken. Ziel des Termins: jede Zeile bestätigen oder durch einen AEM-Wert ersetzen.
Die ID steht als Kommentar an der jeweiligen Stelle in den YAMLs. Nach dem Termin den Wert dort ändern und hier den Status setzen.

**Priorität:** 🔴 = beeinflusst Dispatch/Kosten stark, 🟡 = mittel, ⚪ = Dokumentation/Detail
**Status:** offen / bestätigt / geändert

---

## A – Ökonomie (`airport_economics.yaml`)

| ID | Prio | Annahme | Aktueller Wert | Grundlage | Frage an AEM | Status |
|---|---|---|---|---|---|---|
| A01 | 🔴 | Gaspreismodell | `indexed` (umschaltbar auf `fixed`) | Gaspreis 2026 stark gestiegen | Welcher Gasliefervertrag besteht (Festpreis, Index, Tranchen)? Laufzeit? | offen |
| A02 | 🟡 | Lieferantenmarge Gas | 3,00 €/MWh | Annahme | Aufschlag auf Börsenpreis laut Vertrag? | offen |
| A03 | 🔴 | Gasnetzentgelt inkl. Messung | 12,00 €/MWh (Spanne 8–15) | Annahme | Netzbetreiber, Arbeits- und Leistungspreis, Jahresmenge Gas? | offen |
| A04 | 🔴 | Gas-Festpreis (für `fixed`) | 51,4 €/MWh Commodity (+32,74 Aufschläge = 84,1) | Mittel des Index im Trendjahr | Tatsächlicher Arbeitspreis 2025/2026? | offen |
| A05 | 🟡 | Gas-Index | TTF-Frontmonat (Yahoo) als Ersatz für THE-Spot | einzige frei abrufbare Reihe von hier | Bezug THE-Day-Ahead? Abrechnung täglich/monatlich? | offen |
| A06 | ⚪ | BEHG-Preis | 60 €/t (Korridor 55–65) | Gesetz | Wird der CO₂-Preis 1:1 weitergegeben? | offen |
| A07 | 🔴 | Pelletpreis | 70 €/MWh fest | DEPI Süd Nov. 2026, Mengenrabatt | Bezugspreis €/t, Liefermenge/a, Heizwert laut Lieferant? | offen |
| A08 | ⚪ | Heizölpreis | 140 €/MWh | TECSON Nov. 2026 | Vorrat im Tank, letzter Einkaufspreis? | offen |
| A09 | 🔴 | Rohbiogaspreis | 80 €/MWh fest | e-con-Präsentation | Fest oder indexiert? Gilt er auch für Kessel 2? Take-or-pay? | offen |
| A10 | 🔴 | Erlös BHKW 2 | max(Day-Ahead; 144,7 €/MWh) bis 5.905 MWh_el/a, darüber Day-Ahead | EEG 2021, e-con | Direktvermarktungsvertrag e2m: Vermarktungsentgelt? Flexprämie ausgezahlt? Wechsel ins neue Modell geplant? | offen |
| A11 | 🟡 | Erlös BHKW 1 | Day-Ahead, kein KWKG-Zuschlag, Eigenstrom 3 % | IBN 2014 → Förderung vermutlich ausgelaufen | Vergütungsmodell BHKW 1? Eigenverbrauch? | offen |
| A12 | ⚪ | Energiesteuer-Entlastung KWK (§53a) | nicht angesetzt | – | Wird die Entlastung beantragt? | offen |
| A13 | 🟡 | Startkosten | BHKW 2 20 €, BHKW 1 5 €, Pellet 5 €, Kessel 10 € | Annahme gegen Takten | Wartungsverträge (€/Bh, €/Start)? | offen |
| A14 | 🟡 | Mindestlauf-/stillstandszeiten | BHKW 2 2 h/2 h, BHKW 1 1 h/1 h, Pellet 2 h/1 h, Kessel 3 0,5 h | Annahme, Trend: BHKW 2 Median 4 h an / 6 h aus | Herstellervorgaben, Vorgaben im Leitsystem? | offen |
| A15 | 🟡 | Speicherverlust | 0,5 %/Tag | Annahme | Dämmung, Datenblatt Pufferspeicher? | offen |
| A16 | 🟡 | Notkühler | Strafkosten 1 €/MWh | Annahme | Wann springt der Notkühler an (Rücklauftemperatur, Speicher voll)? | offen |
| A17 | ⚪ | Emissionsfaktoren | Erdgas 201, Heizöl 288, Pellets 20, Biogas 0 g/kWh | UBA/BAFA (e-con-Abfrage) | Eigene Bilanzierungsvorgaben (z. B. FW 309)? | offen |
| A18 | ⚪ | Strombezugstarif | 22 ct/kWh, 6,54 €/kW, Einspeisung 7 ct/kWh | e-con, Standort MM-Nord | Stromtarif AEM-Heizzentrale; Leistungspreis je Monat oder Jahr? | offen |

## B – Anlage und Betrieb (`airport_plant.yaml`)

| ID | Prio | Annahme | Aktueller Wert | Grundlage | Frage an AEM | Status |
|---|---|---|---|---|---|---|
| B01 | 🔴 | Pelletleistung und Zählung | 2 × 220 kW; die Zähler „Pelletkessel 1“ und „Oststrang“ messen dieselbe Wärme | Bilanz schließt nur so | Wo sitzen die beiden Zähler? Ist der alte 330-kW-Kessel noch in Betrieb? | offen |
| B02 | 🟡 | Pellet-Einsatzprofil | konstante Monatsleistung | kein Trend vorhanden | Trendexport der Pelletkessel möglich? | offen |
| B03 | 🟡 | Kessel 2 Leistungsbereich | 4,3 MW nominal, 2,0 MW Untergrenze? | Systembild „2,0–4,3 MW“ | Bedeutet das die Modulation oder eine Leistung je Brennstoff? | offen |
| B04 | 🔴 | Pufferspeicher | 2 × 150 m³, nutzbar 60–95 °C ≈ 11,9 MWh | Trend + Volumen | Anordnung (parallel/seriell), Druckstufe, max. Temperatur, Be-/Entladeleistung? | offen |
| B05 | 🔴 | Biogas-Lieferfenster | Winter 4–12 + 16–24 Uhr, Sommer 6–9 + 19–22 Uhr | e-con Folie 11, passt zum Trend | Datum der Umschaltung Winter/Sommer? Gilt Folie 11 oder 35 (3 Mio. m³, 875/300 kW)? | offen |
| B06 | ⚪ | Biogas-Heizwert | implizit 7,5 kWh/m³ (aus P_el/Gas) | Trend | Methangehalt / Heizwert laut Lieferant? | offen |
| B07 | ⚪ | BHKW 1 Leistung | 290 kW_th nominal, gemessen bis 330 kW | e-con vs. Trend | Datenblatt? | offen |
| B08 | 🔴 | Vorlauftemperatur | konstant 72,4 °C, keine Heizkurve | Sollwert Kessel 3 | Mindest-Vorlauf der Kunden? Ist eine Heizkurve oder ein Absenkbetrieb zulässig? | offen |
| B09 | 🟡 | Verriegelungen | IL1–IL8 aus dem Systembild | Systembild | Vollständig? Weitere Sperren (z. B. Emissionsgrenzen, BImSchG-Stunden)? | offen |
| B10 | 🔴 | Freigabekette BHKW 2 | VNB 1.500 kW, Freigabe durch Direktvermarkter | Systembild S. 3 | Wie läuft der Wochenfahrplan von e2m? Darf ein MPC den Fahrplan beeinflussen? | offen |

## C – Netz und Daten (`airport_strands.yaml`, `airport_network.yaml`, `data/`)

| ID | Prio | Annahme | Aktueller Wert | Grundlage | Frage an AEM | Status |
|---|---|---|---|---|---|---|
| C01 | 🔴 | Last Strang Ost | rekonstruiert aus der Heizwerksbilanz | Trend nur 25.11.2026 | Trendexport Strang Ost (03.WMZ.440) für das ganze Jahr | offen |
| C02 | 🔴 | Zählerzuordnung | Ost-Zähler 25, 26, 30, 34, 42, 46, 88, 89 ohne Station; Ost-Faktor 0,35 | Excel-Ost > Strangzähler | Welche Gebäude hängen an welchem Strang und an welcher Übergabestation? (`data/meter_mapping.csv` mitnehmen) | offen |
| C03 | 🟡 | Nord/Custodial | eigener Abgang seit 09/2025; Geb. 10, 11, 12a–d | Excel + GIS | Welche Gebäude genau? Trenddaten Custodial vor 04/2026? | offen |
| C04 | ⚪ | Unbeschriftete Stationen | N23, N36, N37, N41, N45 (N45 = VR-Bank 3 angenommen) | GeoPDF | Welche Kunden sind das? | offen |
| C05 | ⚪ | Neue Anschlüsse | Kurrle Hotel, Flughafenstraße 3 ohne Verbrauchsdaten | GIS | Seit wann in Betrieb? Zähler? | offen |
| C06 | ⚪ | GIS-Lücken | Geb. 31a/32A/Simulator und Kolbhalle an West angebunden | GIS | Richtig angebunden? DN der Anbindungen? | offen |
| C07 | 🟡 | Netzverluste | UA nach EN 13941 (λ_PUR 0,027, λ_Erde 1,5, 0,8 m Überdeckung) | Annahme | Dämmserie, Verlegetiefe, bekannte Schäden? (Süd: gemessene Verluste ≈ 2 × Modell) | offen |
| C08 | 🟡 | Defekte Stationszähler | Feneberg, Fakt Prüfzentrum, NEUN, conzero, Shelter23 | Trend | Zähler prüfen bzw. andere Datenquelle? | offen |
| C09 | ⚪ | Monatsbilanz | Erzeugung vs. Netz ±10 % je Monat, Jahr geschlossen | Zähler | Was misst der Zähler „GLT-Netz“ (68792149)? | offen |
| C10 | ⚪ | Feiertage | Bayern; Mariä Himmelfahrt nicht gesetzt | `holidays_BY.csv` | Ist der 15.08. in Memmingerberg Feiertag? | offen |

## D – MPC-Betrieb

| ID | Prio | Thema | Frage an AEM | Status |
|---|---|---|---|---|
| D01 | 🔴 | Live-Daten | Zugriff auf Deos-Leitsystem (BACnet/OPC UA/Export)? Abtastrate, Latenz? | offen |
| D02 | 🔴 | Eingriffe | Welche Sollwerte darf der MPC setzen (Freigaben, Leistungen, Speichermanagement)? Wer quittiert? | offen |
| D03 | 🟡 | Prognosen | Gibt es heute Lastprognosen (z. B. e2m nach Außentemperatur)? Weitergabe möglich? | offen |
| D04 | 🟡 | Gemeinde Memmingerberg | Zeitplan Übergabe an e-con-Netz und Netzausbau | offen |
