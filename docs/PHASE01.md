# AI Career Radar — Phase 01 stabilization

## Branch and data safety
- Production: main (GitHub Pages; daily 09:07 KST).
- Backup: backup/phase01-baseline-20261203, baseline commit db2db49a2cf542e8b3283b555daa926e12cc0d4d.
- Development: dev/phase01-stabilization. No changes to site/data.json in this branch.
- Browser records remain in the existing localStorage keys; they are private to the browser and not in GitHub. Use MY 활동 → 기록 백업 before major updates.

## Structure
- site/index.html: markup; site/assets/radar.css: styling; site/assets/radar.js: existing UI and browser data.
- collect.py: compatible command-line entry.
- radar/config.py: sources and patterns; radar/parser.py: HTML and eligibility parsing; radar/adapter.py: network; radar/pipeline.py: orchestration; radar/schema.py: shared validation and atomic writes.
- tests/test_collector.py: parser, schema, existing snapshot, simulated outage, successful refresh.
- tests/browser.spec.cjs: browser workflows using isolated test fixtures, plus actual repository snapshot smoke test. Test fixtures are not published to the live data file.

## Local verification
```sh
python -m unittest discover -s tests -p 'test_*.py' -v
node --check site/assets/radar.js
npm install
npx playwright install chromium
npm run test:browser
```

## Release gate
The branch CI runs Python checks and Playwright on desktop Chromium and Pixel 7 mobile emulation. Inspect GitHub Actions logs and failure artifacts. Do not merge if required tests fail. Production workflow runs collector regression and schema checks before data collection and validates output before deployment. After merge confirm Pages workflow and the live site. The existing collector still targets seven sources; expanded sources, strict eligibility and global coverage belong to later phases.

## Data format
The existing items/sources/results structure and ID algorithm are maintained. Required item fields: id, title, source, url, start, deadline, category, eligibility, region, verified. Dates use YYYY-MM-DD; timestamps contain timezone. No schema migration is required. Invalid output is rejected before replacing the file. On total source failure the last-known records and last_success are retained; current attempt status is updated. Partial failures still need per-source archival/reconciliation in Phase 02.

## Remaining manual checks
Physical devices and the publicly deployed URL should be verified independently. Browser tests use local HTTP in CI (not the published URL). No cross-device sync, full geographic eligibility verification, or email alerts in Phase 01.
