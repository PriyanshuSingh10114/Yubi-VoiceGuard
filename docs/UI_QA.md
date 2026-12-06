# Browser QA

The Playwright suite used Chromium against Uvicorn serving the actual production Vite bundle.

| Check | Result |
| --- | --- |
| Dashboard, live monitor, call explorer, violations, policies, lab, simulations, benchmarks, audit, and settings | Desktop routes opened in both themes; heading visibility and no document overflow asserted. |
| Overview at 1920x1080, 1440x900, 1366x768, 1280x800, 1024x768, 768x1024, 390x844 | No horizontal document overflow on tested route. Tables have their own horizontal scroll container. |
| Simulation lifecycle | Start, refresh during processing, pause, resume, and cancel verified. |
| Adversarial and evidence flow | Ran early-disclosure variants, applied confirmed-violation filter, opened the call and expanded the disclosure event. |
| Benchmark and ledger | Ran a small benchmark and checked persisted results. Verified ledger from the audit view. |
| Theme and responsive navigation | Theme survives reload; mobile menu opens and navigates. |
| Empty, validation, and import | Tenant with zero calls, malformed JSON feedback, valid JSONL import and compliant persisted row were exercised. |
| Console and HTTP | Primary workflow checks unexpected HTTP errors and browser errors. The import test deliberately provokes validation failure. |
| Chart color | Screenshot inspection identified a transient green ring before animation completed. Removed the transition, omitted zero-value segments, and asserted the red violation sector in both themes. |

Actual captures live in [screenshots](screenshots). The overview and evidence captures were inspected for alignment, contrast, spacing and truncation. Every control was not manually inspected at all viewport sizes. Chart tooltip testing, keyboard-only and screen-reader audits, long-record stress testing, and non-Chromium coverage remain open.


## Phase 2 browser matrix

Chromium captured all 11 views in both themes at 1920x1080, 1440x900, 1366x768, 1280x800, 1024x768, 768x1024 and 390x844. The 154 screenshots and per-view overflow checks passed after the chart width correction. The 1440 and 390 captures for all views were inspected in the contact sheet. The individual PNGs are in ignored Playwright test output, and the retained contact sheet is screenshots/phase2-visual-matrix.png.

The Phase 2 workflow adds coverage for the date selector and linked Call Explorer filter, policy validation error recovery, finding acknowledgement after refresh, anchored evidence, downloadable audit JSON, and both benchmark panels. The primary workflow continues to exercise pause, resume, cancellation, job refresh, lab scenarios, ledger verification and theme persistence. Manual screen-reader, cross-browser, and exhaustive per-control checks remain open.
