# Final frontend · Gate 1

The approval boundary is the shared shell and overview. The original overview makes a single lavender percentage dominate the page and repeats decision composition in sparse history. Stage-by-stage architecture is absent.

The overview uses a compact five-metric strip, an 8/4 analytics grid, a single decision visualization, an architectural flow and actionable incident rows. Empty and sparse history stay compact. The shell uses navy surfaces, restrained indigo actions and a waveform inside an original shield outline. Light mode uses white navigation and crisp blue-gray surfaces.

Reference principles were compact navigation and disciplined component alignment, distinct issue and evidence hierarchy, and legible operational scales. [Linear](https://linear.app/now/how-we-redesigned-the-linear-ui) · [Geist](https://vercel.com/geist/introduction) · [Sentry](https://docs.sentry.io/product/issues/issue-details/) · [LangSmith](https://docs.langchain.com/langsmith/observability-quickstart) · [Langfuse](https://langfuse.com/docs/observability/overview) · [Datadog](https://docs.datadoghq.com/dashboards/) · [Grafana](https://grafana.com/docs/grafana/latest/visualizations/dashboards/) · [CrowdStrike](https://www.crowdstrike.com/en-us/platform/next-gen-siem/) · [Stripe](https://docs.stripe.com/dashboard)

## Gate 1 captures

| View | Size | Screenshot |
|---|---|---|
| Dark desktop | 1440 × 900 | [Open](screenshots/final-ui/overview-dark.png) |
| Light desktop | 1440 × 900 | [Open](screenshots/final-ui/overview-light.png) |
| Dark laptop | 1366 × 768 | [Open](screenshots/final-ui/overview-laptop.png) |
| Dark mobile | 390 × 844 viewport, full-page capture | [Open](screenshots/final-ui/overview-mobile.png) |
| Prior dashboard | 1440 × 900 viewport, full-page capture | [Open](screenshots/final-ui/before-overview.png) |
| Sparse history | 1440 × 900 viewport, full-page capture | [Open](screenshots/final-ui/overview-snapshot.png) |

The historical demo runs 96 synthetic calls across two tenants. The captures show Tenant 2, which has 48 calls across the selected seven-day window. The backend records 17 verified compliant, 13 confirmed violations, 14 review required and 4 incomplete evidence. Latency may vary by machine.

To regenerate, start the production build on port 8123 with an empty local database. From PowerShell, set the screenshot flags and run the browser specs with Chromium installed.

~~~powershell
$env:VOICEGUARD_OVERVIEW_GATE = '1'
$env:VOICEGUARD_GATE_ONE = '1'
npm.cmd --prefix frontend run e2e -- overview-visual.spec.ts z-gate-one.spec.ts
~~~

The pipeline displays the processing architecture. The overview uses API reachability, the configured local evaluator, persisted ingestion latency, simulation job status and run-average throughput. Stream connectivity is visible in the shared shell. Recent findings show the selected tenant's newest incidents, including those outside the chart window. Finding links use the first supporting event when one is present.

The Evidence Inspector and the remaining routes are awaiting approval of this gate.

## Verification

- The frontend production build and ESLint completed successfully. Vitest passed 2 tests and pytest passed 53.
- Chromium passed six Playwright scenarios, including the dashboard capture, sparse data, a finding opening its evidence event and mobile navigation. The Gate 1 scenario checked widths from 360 to 1920 pixels in dark and light themes. Two optional capture suites for other routes were skipped.
- The Docker image built locally. The container returned HTTP 200 for the readiness endpoint and frontend.

## Deployment verification on port 8000

The original Gate 1 screenshots came from the test server on port 8123 with an isolated historical fixture. The earlier Docker smoke test used a temporary container and an ephemeral port. Those checks did not verify the persistent Compose deployment on port 8000.

The first HTTP probe in the follow-up investigation already returned the Gate 1 entry point. A preceding local image still contained a different bundle, but the response that originally displayed the old design was unavailable to inspect. The Compose inspection found a single named volume, mounted at /data. The Dockerfile builds the frontend from source and copies the build stage output, and .dockerignore excludes the host dist directory.

The service was rebuilt and recreated using the workspace Compose project.

~~~powershell
docker compose build voiceguard
docker compose up -d --no-deps --force-recreate --wait voiceguard
~~~

Container f94ef9a3990f was healthy and served HTTP 200 from Uvicorn. The HTML and all three linked CSS and JavaScript assets matched the workspace build byte for byte. Fresh Chromium with its HTTP cache disabled reported zero service worker registrations and no page errors. The yubi_evidence volume retained 34 calls and 256 events across the restart.

The fresh [port 8000 screenshot](screenshots/final-ui/overview-docker-port-8000.png) shows the same shell, five metrics, single decision bar, six-stage pipeline and readable findings as the Gate 1 review capture. The deployed Tenant 1 data contains 29 calls in one populated period, so Audit Activity shows the snapshot state. The isolated review fixture spans multiple periods and displays the time series.
