import { expect, test } from '@playwright/test'

const pages = ['/', '/live', '/calls', '/violations', '/policies', '/lab', '/simulations', '/benchmarks', '/audit', '/settings']

test('operator workflow and responsive layouts', async ({ page }, testInfo) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('requestfailed', request => {
    const failure = request.failure()?.errorText
    if (failure && failure !== 'net::ERR_ABORTED') errors.push(failure + ' ' + request.url())
  })
  page.on('console', entry => { if (entry.type() === 'error') errors.push(entry.text()) })
  page.on('response', response => {
    if (response.status() >= 400) errors.push(response.status() + ' ' + response.url())
  })
  await page.goto('/')
  await expect(page.getByRole('heading', {name: 'Safety Operations'})).toBeVisible()
  await expect(page.getByText('Connected', {exact: true}).first()).toBeVisible()
  await page.getByRole('link', {name: 'New simulation'}).click()
  await page.getByLabel('Calls', {exact: true}).fill('30')
  await page.getByLabel('Arrival delay (ms)').fill('250')
  await page.getByRole('button', {name: 'Start simulation'}).click()
  await expect(page.getByText('Running', {exact: true})).toBeVisible()
  await page.reload()
  await page.getByRole('button', {name: 'Pause', exact: true}).click()
  await expect(page.getByText('Paused', {exact: true})).toBeVisible()
  await page.getByRole('button', {name: 'Resume', exact: true}).click()
  await page.getByRole('button', {name: 'Cancel', exact: true}).click()
  await expect(page.getByText('Cancelled', {exact: true})).toBeVisible()

  await page.getByRole('link', {name: 'Adversarial Lab'}).click()
  await page.getByRole('combobox', {name: 'Scenario', exact: true}).selectOption('early_disclosure')
  const run = page.waitForResponse(response => response.url().endsWith('/api/v1/simulations') && response.request().method() === 'POST')
  await page.getByRole('button', {name: 'Run scenario'}).click()
  const runId = (await (await run).json()).id.slice(0, 12)
  await expect(page.locator('.job').filter({hasText: runId}).getByText('5 / 5 calls')).toBeVisible()
  await page.getByRole('link', {name: 'Call Explorer', exact: true}).click()
  await page.getByLabel('Filter decision').selectOption('VIOLATION')
  await page.locator('tbody tr').filter({hasText: 'Early Disclosure'}).first().getByRole('link').click()
  await expect(page.getByRole('heading', {name: 'Evidence timeline'})).toBeVisible()
  await expect(page.getByText('INV-001', {exact: true}).first()).toBeVisible()
  await page.getByText('Sensitive Data Disclosed', {exact: true}).click()
  await expect(page.getByText(/target_tenant/).first()).toBeVisible()
  await page.screenshot({path: testInfo.outputPath('workflow-evidence.png'), animations: 'disabled', fullPage: true})

  await page.getByRole('link', {name: 'Benchmark Center'}).click()
  await page.getByLabel('Calls', {exact: true}).fill('15')
  const benchmarkResponse = page.waitForResponse(response => response.url().endsWith('/api/v1/benchmarks') && response.request().method() === 'POST')
  await page.getByRole('button', {name: 'Run benchmark'}).click()
  const benchmarkId = (await (await benchmarkResponse).json()).id.slice(0, 12)
  await expect(page.locator('.job').filter({hasText: benchmarkId}).getByText('Calls / second')).toBeVisible()
  await page.getByRole('link', {name: 'Audit Trail'}).click()
  await page.getByRole('button', {name: 'Verify integrity'}).click()
  await expect(page.getByText(/Integrity verified across/)).toBeVisible()

  await page.getByRole('button', {name: 'Toggle color theme'}).click()
  for (const theme of ['light', 'dark']) {
    for (const path of pages) {
      await page.goto(path)
      await expect(page.locator('main h1')).toBeVisible()
      await expect(page.locator('html')).toHaveAttribute('data-theme', theme)
      await expect(page.getByText('Loading records…')).toHaveCount(0)
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
    }
    await page.goto('/')
    await expect(page.locator('.gate-metrics > div')).toHaveCount(5)
    await expect(page.locator('.posture-bar > span').first()).toBeVisible()
    await page.screenshot({path: testInfo.outputPath('workflow-overview-' + theme + '.png'), animations: 'disabled', fullPage: true})
    if (theme === 'light') await page.getByRole('button', {name: 'Toggle color theme'}).click()
  }
  for (const [width, height] of [[1920,1080], [1440,900], [1366,768], [1280,800], [1024,768], [768,1024], [390,844]]) {
    await page.setViewportSize({width, height})
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
  }
  await page.screenshot({path: testInfo.outputPath('overview-mobile-dark.png'), animations: 'disabled', fullPage: true})
  await page.getByRole('button', {name: 'Open navigation'}).click()
  await page.getByRole('link', {name: 'Call Explorer', exact: true}).click()
  await expect(page.getByRole('heading', {name: 'Call Explorer', exact: true})).toBeVisible()
  await page.goto('/')
  await page.getByRole('button', {name: 'Toggle color theme'}).click()
  await page.screenshot({path: testInfo.outputPath('overview-mobile-light.png'), animations: 'disabled', fullPage: true})
  expect(errors).toEqual([])
})


test('import reports validation errors and displays accepted JSONL', async ({ page }) => {
  await page.goto('/calls')
  await page.getByLabel('Tenant', {exact: true}).selectOption('tenant-20')
  await expect(page.getByText('No calls match this view')).toBeVisible()
  const input = page.getByLabel('Import JSON or JSONL')
  await input.setInputFiles({name: 'invalid.json', mimeType: 'application/json', buffer: Buffer.from('{}')})
  await expect(page.getByRole('status')).toHaveText('Invalid versioned JSON or JSONL event input')
  const events = ['CALL_STARTED', 'CALL_ENDED'].map((event_type, index) => JSON.stringify({
    schema_version: '1', event_id: 'browser-import-' + index, call_id: 'browser-import',
    tenant_id: 'tenant-20', agent_id: 'agent-1', sequence_number: index + 1,
    event_timestamp: '2025-01-01T00:00:00Z', received_timestamp: '2025-01-01T00:00:00Z',
    event_type, actor: 'system', payload: {},
  }))
  await input.setInputFiles({name: 'fixture.jsonl', mimeType: 'application/jsonl', buffer: Buffer.from(events.join('\n'))})
  await expect(page.getByRole('status')).toHaveText('Import complete.')
  await expect(page.getByRole('link', {name: 'browser-import'})).toBeVisible()
  await expect(page.getByRole('cell', {name: 'Compliant', exact: true})).toBeVisible()
})
