import { expect, test } from '@playwright/test'

test('Gate 1 captures real historical audit trends across themes and viewports', async ({page, request}) => {
  test.skip(process.env.VOICEGUARD_GATE_ONE !== '1', 'Gate 1 screenshot run')
  const response = await request.post('/api/v1/simulations', {data: {
    calls: 96, tenants: 2, agents: 4, scenario: 'mixed', seed: 42, violation_rate: 0.35,
    start_at: new Date(Date.now() - 6 * 86400000).toISOString(), spacing_seconds: 5400,
  }})
  expect(response.ok()).toBeTruthy()
  const {id} = await response.json()
  await expect.poll(async () => (await (await request.get('/api/v1/simulations/' + id)).json()).status).toBe('COMPLETED')

  await page.goto('/')
  await page.getByLabel('Tenant', {exact: true}).selectOption('tenant-2')
  await page.getByLabel('Call time range').selectOption('7d')
  const summary = await request.get('/api/v1/dashboard/summary?window=7d', {headers: {'X-Tenant-ID': 'tenant-2'}})
  expect(summary.ok()).toBeTruthy()
  const {total} = await summary.json()
  expect(total).toBeGreaterThan(0)
  await expect(page.locator('.gate-metrics > div').first().locator('dd').first()).toHaveText(String(total))
  await expect(page.locator('.recharts-line').first()).toBeVisible()
  const finding = page.locator('.gate-findings li a').first()
  await expect(finding).toHaveAttribute('href', /^\/calls\/.+#/)
  await page.locator('.gate-pipeline summary').first().click()
  await expect(page.locator('.gate-pipeline details').first()).toHaveAttribute('open', '')
  await page.locator('.gate-pipeline summary').first().click()
  const capture = (name: string, fullPage = false) => page.screenshot({
    path: '../docs/screenshots/final-ui/overview-' + name + '.png', animations: 'disabled', fullPage,
  })
  const themeButton = page.getByRole('button', {name: 'Toggle color theme'})
  const sizes = [[1920,1080], [1440,900], [1366,768], [1280,800], [1024,768], [768,1024], [390,844], [360,800]]
  for (const theme of ['dark', 'light']) {
    await expect(page.locator('html')).toHaveAttribute('data-theme', theme)
    for (const [width, height] of sizes) {
      await page.setViewportSize({width, height})
      await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
      if (width === 1440) {
        expect((await page.getByRole('heading', {name: 'Recent safety findings'}).boundingBox())?.y).toBeLessThan(height)
        await capture(theme)
      }
      if (theme === 'dark' && width === 1366) await capture('laptop')
      if (theme === 'dark' && width === 390) await capture('mobile', true)
    }
    if (theme === 'dark') await themeButton.click()
  }
  const evidenceId = (await finding.getAttribute('href'))!.split('#')[1]
  await finding.click()
  await expect(page.locator('details[id]').filter({visible: true}).and(page.locator('[id=' + JSON.stringify(evidenceId) + ']'))).toHaveAttribute('open', '')
  await page.goto('/')
  await page.getByRole('button', {name: 'Open navigation'}).click()
  await expect(page.getByRole('dialog', {name: 'Workspace navigation'})).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('button', {name: 'Open navigation'})).toBeFocused()
})
