import { expect, test } from '@playwright/test'

test('overview defaults dark and renders sparse history as a snapshot', async ({ page, request }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', {name: 'Safety Operations'})).toBeVisible()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await page.getByLabel('Call time range').selectOption('1h')
  await expect(page.getByText('No audits in this time range')).toBeVisible()
  await page.getByLabel('Call time range').selectOption('all')
  const response = await request.post('/api/v1/simulations', {data: {calls: 18, tenants: 1, scenario: 'early_disclosure'}})
  expect(response.ok()).toBeTruthy()
  const {id} = await response.json()
  await expect.poll(async () => (await (await request.get('/api/v1/simulations/' + id)).json()).status).toBe('COMPLETED')
  await page.reload()
  await expect(page.locator('.gate-metrics > div').first()).toBeVisible()
  if (process.env.VOICEGUARD_OVERVIEW_GATE === '1') {
    await expect(page.getByText('Audits in one populated period')).toBeVisible()
    await expect(page.locator('.recharts-wrapper')).toHaveCount(0)
    await page.screenshot({path: '../docs/screenshots/final-ui/overview-snapshot.png', fullPage: true})
  }
})
