# VoiceGuard console redesign

The baseline used a visually heavy sidebar, large undifferentiated KPI cards, a large donut, a generic call list on the overview, and the same composition for monitoring and overview. Findings and event evidence occupied disconnected vertical sections. Workload controls put execution feedback below the form, and the benchmark page made exact comparison difficult. Focus behavior, collapsible navigation, active filters and accessible scroll regions need explicit treatment.

1. Define semantic light and dark tokens, compact typography and an application shell with a collapsible rail and keyboard-accessible mobile drawer.
2. Recompose the overview around five separate decision totals, real historical activity, recent findings and processing health. Give monitoring its own bounded, pausable feed.
3. Build the investigation workspace around supporting event IDs, structured before/after state and anchored evidence. Improve the call and finding tables with scope-preserving filters.
4. Pair workload configuration with actual progress and observed results. Organize policy, benchmark, ledger and system views around their primary tasks.
5. Preserve backend semantics and existing routes. Check production bundle behavior with actual synthetic records in Chromium at seven sizes in both themes, then inspect and retain before/after captures.


## Delivered design

The overview now fits five distinct decision KPIs, historical lines, decision distribution, processing health and the first findings on a typical laptop screen. Live Monitoring uses a separate 20-record audit feed and a display pause that leaves backend jobs running. Both views maintain tenant scope, and time-range analytics use the stored UTC bucket boundaries.

Call Explorer has compact rows, agent and decision controls, server sorting, pagination, active-range feedback, copyable IDs and scoped import. The Evidence Inspector pairs the chronological timeline with actual rule findings and before/after state. Linked evidence is highlighted by persisted event ID. When a selected event leaves state unchanged, the inspector uses the nearest recorded transition from the visible evidence page and labels it as unchanged. If state context is absent, it shows the unavailable state.

The Violation Center presents a selectable queue and persistent actions, with confirmation before dismissal. The Policy Registry pairs inline YAML validation with versioned, copyable rule definitions. The Adversarial Lab shows expected fixture decisions beside observed calls in the selected tenant. Simulation Studio presents presets and real progress next to configuration. Benchmark Center separates core and stored runs from recorded HTTP latency and two independent confusion matrices. Audit Trail exposes local integrity states and inspectable checksums. System Settings groups read-only runtime values beside the working theme preference.

The centralized CSS uses semantic palette tokens, a compact type scale, tabular metrics and system monospace fallbacks. Shared UI components cover page titles, panels, statuses, copy controls and feedback states. The persistent desktop rail, mobile drawer and chart layout use the existing React, Router, Recharts and TanStack dependencies.

Backend extensions are additive read behavior for ordered calls, findings by agent, recent finding order and producer configuration status. Existing defaults and tenant restrictions remain intact. There were no changes to safety decisions, policy evaluation, audit ledger writes or stored benchmark results.

## Screenshot inventory

All links refer to Chromium captures of the actual app with synthetic data.

| View | Browser capture |
| --- | --- |
| Original console and evidence | [Baseline matrix](screenshots/redesign/before-matrix.png), [original overview](screenshots/redesign/before-overview-light.png), [original evidence](screenshots/redesign/before-evidence.png) |
| Overview | [Light](screenshots/redesign/overview-light.png), [dark](screenshots/redesign/overview-dark.png) |
| Live Monitoring and Call Explorer | [Monitoring](screenshots/redesign/live-monitoring.png), [calls](screenshots/redesign/call-explorer.png) |
| Evidence Inspector and Violation Center | [Evidence](screenshots/redesign/evidence-inspector.png), [violations](screenshots/redesign/violation-center.png) |
| Policy Registry and Adversarial Lab | [Registry](screenshots/redesign/policy-registry.png), [lab](screenshots/redesign/adversarial-lab.png) |
| Simulation Studio | [Configuration](screenshots/redesign/simulation-config.png), [running](screenshots/redesign/simulation-running.png) |
| Benchmark, audit and system | [Benchmarks](screenshots/redesign/benchmark-center.png), [audit](screenshots/redesign/audit-trail.png), [settings](screenshots/redesign/system-settings.png) |
| Mobile | [Navigation](screenshots/redesign/mobile-navigation.png), [evidence](screenshots/redesign/mobile-evidence.png) |
| Redesigned matrix | [All 11 views in both themes](screenshots/redesign/after-matrix.png) |

The before and after matrices use independent synthetic runs. Differences in counts are fixture differences.

## Verification

The browser matrix covers 1920×1080, 1440×900, 1366×768, 1280×800, 1024×768, 768×1024 and 390×844 across both themes. It checks for unintended document overflow and retains 154 individual captures in Playwright's ignored output. All eleven views were visually inspected through the 1440px and 390px captures. Mobile tables retain horizontal scrolling within their data regions. The focused workflows exercise filters, modal navigation, theme persistence, simulation actions, policy validation, audit verification, review persistence, JSONL handling, benchmarks and evidence export. Representative primary, secondary, accent and critical text pairs were checked and ranged from 5.12:1 to 17.85:1. This is a token contrast check rather than a complete accessibility audit.

Ruff and 52 backend tests passed. The local Docker build served the frontend and API and verified all 34 sample ledger entries with networking disabled. Production queue depth remains unavailable from the current API, and the dashboard omits that metric. Simulation concurrency is set by the existing service, while the benchmark runner retains its functional concurrency control. Browser verification was performed in Chromium. Broader browser and assistive-technology coverage remains open.

The screenshot review caught two subtler integration issues. An anchored mobile full-page capture showed the sticky header at its scrolled position, so capture now resets scroll after expanding the linked event. Benchmark cards inherited zero-valued simulation counters; those counters now appear only on simulations. Stored benchmark runs and simulations link to the matching call IDs, while core-only runs keep their real timing and decision matrix.

Run browser verification against the built app on port 8123 with npm --prefix frontend run e2e. Set VOICEGUARD_VISUAL_MATRIX=1 to include the full capture matrix and the individually named product screenshots.

The evidence capture also exposed an asynchronous deep-link defect. The event query could complete while the call metadata was still loading, so the target event had no mounted element when the expand effect ran. The effect now reacts to both data sources. A Chromium regression delays the call metadata response and verifies that the referenced disclosure still opens.

The final packaged build reached cached Compose readiness in 23.10 seconds on the local test host. Its isolated offline sample evaluation checked 34 ledger entries in 0.34 seconds. These timings concern packaging and smoke verification, not the recorded benchmark workloads.

The final production bundle passed ESLint, strict TypeScript, all 2 Vitest tests and all 6 Playwright tests. The monitored end-to-end workflow reported no unexpected browser console errors, HTTP error responses or failed requests. Expected validation errors were exercised separately.
