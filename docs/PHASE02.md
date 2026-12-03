# Phase 02 — Incremental collection engine

## Objective
A listing omission is not cancellation. Store prior notices permanently in schema v2 and recheck known source URLs. The main list shows previously verified notices within their recorded period, with explicit stale/conflict warnings; the archive also exposes upcoming, expired, cancelled and restricted records.

## Architecture
- radar/sources.py: independent source descriptors; existing seven live sources retained.
- radar/source_types.py: HTML, JSON API and RSS/Atom discovery. Feeds must be individually approved, same-origin, and followed by detail verification.
- radar/network.py: bounded retries, same-origin redirect checks, robots policy, rate pacing, strict TLS, time and size limits.
- radar/adapter.py: known URL rechecks, bounded pagination, public JSON-LD extraction, per-source status and observation evidence.
- radar/render.py: optional Playwright public DOM renderer, opt-in only, same-origin resource mediation through the policy-aware client. No live source currently enables this option. Future source onboarding must validate policy and actual results first.
- radar/identity.py: canonical URL and conservative overlapping-date matching; aliases retain existing IDs.
- radar/archive.py: append-only catalog identity, source evidence, change history, explicit lifecycle and freshness states.
- radar/recovery/phase01.json: previous backup snapshot. Recovery is idempotent.
- radar/schema.py: v1 backward compatibility, v2 validation and atomic output.
- tests: offline parser/network/identity/archive regressions, browser regressions, optional dynamic browser fixture, live source integration using a temporary copy.

## Data semantics
- status: open / upcoming / closed (date elapsed) / cancelled / closed_explicit / restricted.
- freshness: confirmed (primary detail parsed or explicit status observed), unconfirmed (prior observation preserved), conflict (sources differ on dates).
- source_urls: observed URLs, last check/confirmation, per-source state; 404/410 is missing, NOT cancellation.
- first_seen and canonical ID are preserved; alias_ids keeps cross-post IDs. Browser saved activities migrate only if the destination has no existing record.
- history: discovery, recovery, update, status transition and reopening evidence. Unchanged records do not produce duplicate events.
- No source is treated as complete when the list structure is unknown, requests fail, or page/candidate budgets are hit. Partial results remain usable without replacing history.
- Retained records may be stale; exact eligibility, dates and terms must be checked at source. Cross-post conflicts are not silently resolved.
- Active and recently closed records are prioritized for direct rechecks; older closed history remains archived.

## Release and limitations
Run `python -m unittest discover -s tests -p 'test_*.py' -v`, `npm run test:browser`, `PYTHONPATH=. python tests/render_check.py`, and `PYTHONPATH=. python tests/live_check.py` (network integration; production snapshot untouched).
The live integration test must preserve all IDs from baseline and backup, with at least one actually parsed source. Live JSON/RSS providers and per-site dynamic browser onboarding are Phase 03/04 work; the transport implementations are fixture-tested. Existing SSL failures remain visible; never disable TLS verification. Source discovery limits mean exhaustive coverage is not guaranteed. Source-specific semantic parsing and international eligibility improvements are later phases.
