import { mkdir, readFile } from 'node:fs/promises'
import { expect, test } from '@playwright/test'

test('capture all console routes at seven sizes in both themes', async ({page, request}, info) => {
  test.skip(process.env.VOICEGUARD_VISUAL_MATRIX !== '1', 'Opt-in screenshot matrix')
  test.setTimeout(240_000)
  const response = await request.post('/api/v1/simulations', {
    data: {calls: 4, scenario: 'early_disclosure', tenants: 1, seed: 761},
  })
  const job = await response.json()
  await expect.poll(async () => (await (await request.get('/api/v1/simulations/' + job.id)).json()).status)
    .toBe('COMPLETED')
  const routeNames = {
    overview: '/', live: '/live', calls: '/calls', evidence: '/calls/' + job.id.slice(0, 12) + '-761-0',
    policies: '/policies', findings: '/violations', lab: '/lab', simulations: '/simulations',
    benchmarks: '/benchmarks', audit: '/audit', settings: '/settings',
  }
  const sizes = [[1920,1080], [1440,900], [1366,768], [1280,800], [1024,768], [768,1024], [390,844]]
  const directory = info.outputPath('matrix')
  await mkdir(directory, {recursive: true})
  const summary: string[] = []
  await page.goto('/')
  for (const theme of ['light', 'dark']) {
    await page.evaluate(value => localStorage.setItem('voiceguard-theme', value), theme)
    for (const [name, route] of Object.entries(routeNames)) {
      await page.goto(route)
      await expect(page.locator('html')).toHaveAttribute('data-theme', theme)
      await expect(page.locator('main h1')).toBeVisible()
      await expect(page.getByText(/Loading records/)).toHaveCount(0)
      await expect(page.getByRole('alert')).toHaveCount(0)
      for (const [width, height] of sizes) {
        await page.setViewportSize({width, height})
        await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth),
          {message: name + ' ' + theme + ' ' + width}).toBeLessThanOrEqual(width)
        const path = directory + '/' + name + '-' + theme + '-' + width + '.png'
        await page.screenshot({path, animations: 'disabled'})
        if (width === 1440 || width === 390) {
          const data = await readFile(path)
          summary.push('<figure><figcaption>' + name + ' / ' + theme + ' / ' + width +
            '</figcaption><img src="data:image/png;base64,' + data.toString('base64') + '"></figure>')
        }
      }
    }
  }
  await page.setViewportSize({width: 1800, height: 850})
  await page.setContent('<style>body{display:grid;grid-template-columns:repeat(4,1fr);background:#dedfe5;gap:12px;font:16px sans-serif}figure{margin:0}img{width:100%;height:248px;object-fit:contain;object-position:top left}figcaption{margin:6px 0}</style>' + summary.join(''))
  await page.screenshot({path: '../docs/screenshots/visual-system/after-matrix.png', fullPage: true})
})

