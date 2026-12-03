# PHASE 03 — Domestic collection expansion

- Existing seven collectors retained; 23 additional domestic source configurations in `radar/domestic.py` (30 attempted sources total).
- Corporate, public-sector and regional channels are grouped; research-only candidates in `radar/domestic_candidates.json` are not counted as operational.
- Public browser rendering is limited to explicitly configured hosts, observes robots policy and does not bypass access restrictions. Official operator discovery links are limited to curated origins.
- Domestic broad parser requires a matching detail title, AI evidence, an evaluated deliverable, explicitly labelled application dates and broad individual eligibility. Uncertain cases are not silently marked open. Existing archive retains old records and alias IDs.
- Quality gate includes parser regression, browser tests and live integration against a temporary copy. Live integration requires successful validated rows from a new domestic source and preservation of historical IDs and aliases.
- Source status is evidence-based: configured does not imply successful. Zero matching results, partial parsing, access failures and unrecognized layouts are reported separately. Research-only entries require additional parser or endpoint work. Regional eligibility is not inferred from the organizer location. Certificate schedules and individual support-program forms remain separate future parsing tasks.
- Deployment must pass the existing public artifact byte-verification checks.
