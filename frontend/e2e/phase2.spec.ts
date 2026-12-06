import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

test('phase 2 date filters, policy feedback, review persistence and evidence export', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel('Call time range').selectOption('1h')
  await expect(page.getByText('No audits in this time range')).toBeVisible()
  await page.getByRole('link', { name: 'Explore calls' }).click()
  await expect(page).toHaveURL(/window=1h/)
  await expect(page.getByText('No calls match this view')).toBeVisible()

  await page.getByRole('link', { name: 'Policy Registry' }).click()
  await page.getByLabel('Policy YAML').fill('rules: [')
  await page.getByRole('button', { name: 'Validate policy' }).click()
  await expect(page.getByRole('alert')).toHaveText('Invalid policy configuration')
  await page.getByLabel('Policy YAML').fill(readFileSync('../policies/default.yaml', 'utf8'))
  await page.getByRole('button', { name: 'Validate policy' }).click()
  await expect(page.getByRole('status')).toContainText('Valid policy 1.0.0')

  const simulation = await page.request.post('/api/v1/simulations', {
    data: {calls: 5, seed: 997, tenants: 1, scenario: 'early_disclosure'},
  })
  expect(simulation.ok()).toBeTruthy()
  const {id} = await simulation.json()
  await expect.poll(async () => (await (await page.request.get('/api/v1/simulations/' + id)).json()).status)
    .toBe('COMPLETED')
  await page.getByRole('link', { name: 'Violation Center' }).click()
  await page.getByLabel('Search findings').fill(id.slice(0, 12))
  const finding = page.locator('.finding').filter({hasText: id.slice(0, 12)}).first()
  await finding.getByRole('button', {name: 'Acknowledged'}).click()
  await expect(finding.getByRole('button', {name: 'Acknowledged'})).toBeDisabled()
  await page.reload()
  await page.getByLabel('Search findings').fill(id.slice(0, 12))
  await expect(finding.getByRole('button', {name: 'Acknowledged'})).toBeDisabled()

  const evidence = finding.locator('a[href*="#"]').first()
  const href = (await evidence.getAttribute('href'))!
  const [callPath, anchor] = href.split('#')
  await page.route('**/api/v1' + callPath, async route => {
    await new Promise(resolve => setTimeout(resolve, 350))
    await route.continue()
  })
  await evidence.click()
  await expect(page.locator('details').filter({has: page.getByText('Sensitive Data Disclosed')})).toHaveAttribute('open', '')
  expect(await page.evaluate(id => document.getElementById(id)?.tagName, anchor)).toBe('DETAILS')
  await expect(page.locator('details[open]').getByText('Synthetic Fixture')).toBeVisible()
  await page.context().grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.getByRole('button', {name: 'Copy call ID', exact: true}).click()
  await expect(page.getByRole('status').filter({hasText: 'Copied'})).toBeVisible()
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(new URL(page.url()).pathname.split('/').at(-1))
  const download = page.waitForEvent('download')
  await page.getByRole('button', {name: 'Export audit JSON'}).click()
  expect((await download).suggestedFilename()).toMatch(/\.json$/)
  await page.getByRole('link', {name: 'Benchmark Center'}).click()
  await expect(page.getByRole('heading', {name: 'Independent fixture accuracy'})).toBeVisible()
  await expect(page.getByRole('heading', {name: 'Recorded local HTTP ingestion'})).toBeVisible()
  await expect(page.getByRole('table', {name: ''}).first()).toBeVisible()
})

