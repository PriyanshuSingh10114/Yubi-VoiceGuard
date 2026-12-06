# VoiceGuard visual specification

The console uses a graphite instrument panel with a violet audit signal. Dark is the initial theme. Light uses warm off-white working surfaces and retains the graphite navigation rail. Inter with system fallback and tabular numerals keep operational values legible. The brand combines a shield boundary with an audio signal.

The overview opens with an integrated posture surface. Compliance is the focal metric, supported by a proportional outcome bar and four subordinate values. The runtime strip connects it to a two-column incident and activity workspace. Zero, one, and multiple populated periods use distinct visualizations. The investigation workspace uses a connected event rail beside the finding and recorded state inspector. Workload settings and execution use separate surfaces. Open sections, thin rules and selective elevation organize the remaining views. Actual API responses drive counts and outcome colors. The opt-in synthetic workload uses explicit UTC start and spacing settings.

## Workflows and data

The event timeline distinguishes actor, provenance and linked evidence. The inspector uses the recorded transition and identifies whether the selected event is supporting evidence. The Violation Center has a split queue and detail layout. Live Monitoring separates display pause from workload pause and reports stream, idle and degraded states. Simulation Studio groups settings and can preview the exact number of synthetic arrivals for up to 32 calls, or show a labeled estimate for larger workloads. Adversarial Lab compares a scenario's expected outcome with actual audited decisions and links to triggered checks. Benchmarks retain measured percentiles, throughput, operating context and confusion matrices.

To generate historical data, open Simulation Studio, expand **Synthetic historical dataset** and set the UTC start time and call spacing. The simulator persists those event timestamps with the generated events. Recent date ranges keep their minute, hourly or daily windows. The adaptive all-time view uses daily buckets for up to 31 days of observed span and monthly buckets otherwise. The default API aggregation remains available.

## Browser captures

- [Before](screenshots/visual-system/before-overview.png) and [before matrix](screenshots/visual-system/before-matrix.png)
- [Overview, dark](screenshots/visual-system/overview-dark.png), [overview, light](screenshots/visual-system/overview-light.png) and [single-bucket snapshot](screenshots/visual-system/overview-snapshot.png)
- [Evidence Inspector](screenshots/visual-system/evidence-inspector.png) and [mobile Evidence Inspector](screenshots/visual-system/mobile-evidence.png)
- [Simulation Studio](screenshots/visual-system/simulation-config.png), [active simulation](screenshots/visual-system/simulation-running.png), [Adversarial Lab](screenshots/visual-system/adversarial-lab.png) and [Benchmark Center](screenshots/visual-system/benchmark-center.png)
- [All routes in both themes](screenshots/visual-system/after-matrix.png) and [mobile navigation](screenshots/visual-system/mobile-navigation.png)

The screenshot fixture is explicitly synthetic. The historical chart uses evaluation calls created through the Simulation Studio form and then read from the persisted history endpoint. Live queue depth and memory are unavailable from the current telemetry, and the UI omits those measurements. Browser verification targets Chromium.

The final activity chart uses elapsed UTC time on its horizontal axis. A screenshot review caught a monthly label that omitted the year and a categorical axis that gave long and short gaps the same width. Month labels now retain the year, and spacing reflects elapsed time.

## Verification

The production Vite build, TypeScript, ESLint, 2 Vitest tests, all 7 Playwright tests, Ruff, and 53 Python tests passed. Chromium captured 154 route, theme and viewport combinations. The desktop and mobile contact sheet was visually inspected, with full-size checks for the overview, trace, simulation, lab and benchmark views. The monitored end-to-end workflow reported no unexpected console or network errors. The native sample smoke run audited 34 calls and verified all 34 ledger entries. Cross-browser and screen-reader audits remain open.
