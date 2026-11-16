# v12_shifted (archive, 2026-11-16)

All v12 results computed BEFORE the fix of the +1 h index offset in `calion/models/network_manager.py::_coerce_profile_dict`
(network supply/return temperature of hour t taken from hour t+1, since v9-E1 2026-10-23; REPORT_v12.md "STOPP 2026-11-16 11:30").
Not used in the paper. Kept for the effect measurement (runs_v12.csv: old value + difference per recomputed point).

- stufe1/            Stufe 1 points (tags p2-v12-stufe1 / p2-v12-stufe1b), incl. the three jobs killed 2026-11-16 (MM-HK2-WP1-T14-source_wegab,
                     SB-HK0-WP8-T146-hub, SB-HK0-WP0-T146-hub second pass; incomplete)
- _wegab/c1, c2      D0 tests (Weg AB)
- *-PIN0, MM-HK0-WP1-T14-source, SB-HK0-WP8-T146-source   C0 / Weg-A tests
