# Phase 05 — Detailed notice analysis (initial implementation)

This branch is based on the corrected Phase 04 development commit 45648a80903606ecb3482f8afb6376e60c70840e. It must not be merged before Phase 04 is validated and deployed.

Initial implementation: 16 Korean/English labelled fields covering organiser, operator, required submissions, judging, prizes, fees, team, format/location, announcement, AI policy, rights, publication, duplicate entries, certificate, eligibility and application. Exact matching notice title and related-content boundary reduce unrelated extraction. Values are original source excerpts (not interpreted legal permission); missing values are explicitly unknown. Each field has its source URL. Schema validation and archive change tracking are included. Domestic and international adapters attach details; no change to historical IDs or original site/data.json.

Tests: offline parser and archive regression, evidence URL validation, desktop/mobile UI fixtures. Actual extraction accuracy needs labelled real notice samples. Follow-up work: exact domestic cutoff time, richer organiser/eligibility semantics, prize/currency normalisation, attachment parsing, source-specific layouts, copyright/reuse assessment, and actual integration/release checks. No automatic OCR or full translation yet.
