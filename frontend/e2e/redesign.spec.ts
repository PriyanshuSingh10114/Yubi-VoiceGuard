import { mkdir } from 'node:fs/promises'
import { expect, test } from '@playwright/test'

test('sidebar, live display controls, call filters and configured presets', async ({page}) => {
  await page.goto('/')
  await page.getByRole('button', {name: 'Collapse sidebar'}).click()
  await expect(page.locator('.shell')).toHaveClass(/rail-collapsed/)
  await page.reload()
  await expect(page.getByRole('button', {name: 'Expand sidebar'})).toBeVisible()
  await page.getByRole('button', {name: 'Expand sidebar'}).click()
  await page.getByRole('link', {name: 'Live Monitoring'}).click()
  await page.getByRole('button', {name: 'Pause display'}).click()
  await expect(page.getByLabel('Live finding severity')).toBeDisabled()
  await expect(page.getByText('Display paused; jobs continue running')).toBeVisible()
  await page.getByRole('button', {name: 'Resume display'}).click()
  await page.getByLabel('Live finding severity').selectOption('CRITICAL')
  await expect(page.getByLabel('Live finding severity')).toHaveValue('CRITICAL')

  await page.getByRole('link', {name: 'Call Explorer'}).click()
  await page.getByLabel('Sort calls').selectOption('recent')
  await page.getByLabel('Filter by agent').fill('absent-agent')
  await expect(page.getByText('No calls match this view')).toBeVisible()
  await page.getByRole('button', {name: 'Clear filters'}).click()
  await expect(page.getByLabel('Filter by agent')).toHaveValue('')
  await page.getByRole('link', {name: 'Adversarial Lab'}).click()
  await expect(page.getByRole('combobox', {name: 'Scenario', exact: true})).toHaveValue('early_disclosure')
  await page.getByRole('link', {name: 'Simulation Studio'}).click()
  await page.getByLabel('Preset').selectOption('quick')
  await expect(page.getByLabel('Calls', {exact: true})).toHaveValue('8')
  await page.getByRole('button', {name: 'Preview event volume'}).click()
  await expect(page.getByText('Exact for this configuration')).toBeVisible()
  await page.setViewportSize({width: 390, height: 844})
  await page.getByRole('button', {name: 'Open navigation'}).click()
  await expect(page.getByRole('dialog', {name: 'Workspace navigation'})).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('button', {name: 'Open navigation'})).toBeFocused()
})

test('capture product views with real synthetic audit history', async ({page, request}) => {
  test.skip(process.env.VOICEGUARD_VISUAL_MATRIX !== '1', 'Opt-in product screenshots')
  test.setTimeout(120_000)
  const directory = '../docs/screenshots/visual-system'
  await mkdir(directory, {recursive: true})
  await page.goto('/simulations')
  await page.getByLabel('Calls', {exact: true}).fill('96')
  await page.getByLabel('Arrival delay (ms)').fill('0')
  await page.getByText('Synthetic historical dataset', {exact: true}).click()
  await page.getByLabel('Start date and time (UTC)').fill(new Date(Date.now() - 6 * 86_400_000).toISOString().slice(0, 16))
  await page.getByLabel('Call spacing (seconds)').fill('5400')
  const historyResponse = page.waitForResponse(response => response.url().endsWith('/api/v1/simulations') && response.request().method() === 'POST')
  await page.getByRole('button', {name: 'Start simulation'}).click()
  const submitted = await historyResponse
  expect(submitted.ok()).toBeTruthy()
  const historyJob = await submitted.json()
  await expect.poll(async () => (await (await request.get('/api/v1/simulations/' + historyJob.id)).json()).status, {timeout: 15000}).toBe('COMPLETED')
  const fixture = await request.post('/api/v1/simulations', {data: {
    calls: 5, scenario: 'early_disclosure', tenants: 1, seed: 515,
  }})
  const job = await fixture.json()
  await expect.poll(async () => (await (await request.get('/api/v1/simulations/' + job.id)).json()).status).toBe('COMPLETED')
  const call = job.id.slice(0, 12) + '-515-0'
  const audit = await (await request.get('/api/v1/calls/' + call)).json()
  const evidence = '/calls/' + call + '#' + audit.findings[0].event_ids[0]
  for (const persistence of [false, true]) {
    const run = await request.post('/api/v1/benchmarks', {data: {calls: 30, persistence, concurrency: 1}})
    expect(run.ok()).toBeTruthy()
    const {id} = await run.json()
    await expect.poll(async () => (await (await request.get('/api/v1/benchmarks/' + id)).json()).status).toBe('COMPLETED')
  }
  const routes = {
    'live-monitoring': '/live', 'call-explorer': '/calls', 'evidence-inspector': evidence,
    'violation-center': '/violations', 'policy-registry': '/policies', 'adversarial-lab': '/lab',
    'simulation-config': '/simulations', 'benchmark-center': '/benchmarks', 'audit-trail': '/audit',
    'system-settings': '/settings',
  }
  await page.goto('/')
  await page.getByLabel('Call time range').selectOption('7d')
  await expect(page.locator('.recharts-line').first()).toBeVisible()
  await page.screenshot({path: directory + '/overview-dark.png', fullPage: true})
  await page.getByRole('button', {name: 'Toggle color theme'}).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light')
  await page.screenshot({path: directory + '/overview-light.png', fullPage: true})
  await page.getByRole('button', {name: 'Toggle color theme'}).click()
  for (const [name, route] of Object.entries(routes)) {
    await page.goto(route)
    await expect(page.locator('main h1')).toBeVisible()
    await expect(page.getByRole('status').filter({hasText: 'Loading records'})).toHaveCount(0)
    if (name === 'benchmark-center') {
      const core = page.locator('.job').filter({hasText: 'Core workload'})
      await expect(core).toHaveCount(1)
      const persisted = page.locator('.job').filter({hasText: 'Storage-backed workload'})
      await expect(persisted.getByRole('link', {name: 'Explore calls'})).toHaveAttribute('href', /^\/calls\?search=[a-f0-9]{12}$/)
      await expect(core.getByText('0 violations')).toHaveCount(0)
      await expect(core.getByRole('link', {name: 'Explore calls'})).toHaveCount(0)
    }
    if (name === 'evidence-inspector') {
      await expect(page.locator('details[open]').first()).toBeVisible()
      await page.getByText('Customer Utterance', {exact: true}).first().click()
      const linked = page.getByText('Sensitive Data Disclosed', {exact: true}).first()
      await linked.click()
      await linked.click()
      await page.evaluate(() => scrollTo(0, 0))
    }
    await page.screenshot({path: directory + '/' + name + '.png', fullPage: true})
  }
  await page.goto('/simulations')
  await page.getByLabel('Calls', {exact: true}).fill('50')
  await page.getByLabel('Arrival delay (ms)').fill('400')
  await page.getByRole('button', {name: 'Start simulation'}).click()
  await expect(page.getByRole('button', {name: 'Pause', exact: true})).toBeVisible()
  await expect.poll(async () => Number(await page.locator('.job').filter({has: page.getByRole('button', {name: 'Pause', exact: true})})
    .getByRole('progressbar').getAttribute('aria-valuenow')), {timeout: 10_000}).toBeGreaterThan(0)
  await page.screenshot({path: directory + '/simulation-running.png', fullPage: true})
  await page.getByRole('button', {name: 'Cancel', exact: true}).click()
  await page.setViewportSize({width: 390, height: 844})
  await page.getByRole('button', {name: 'Open navigation'}).click()
  await expect(page.getByRole('dialog', {name: 'Workspace navigation'})).toBeVisible()
  await page.screenshot({path: directory + '/mobile-navigation.png'})
  await page.goto(evidence)
  await expect(page.locator('details[open]').first()).toBeVisible()
  await page.evaluate(() => scrollTo(0, 0))
  await page.screenshot({path: directory + '/mobile-evidence.png', fullPage: true})
})

