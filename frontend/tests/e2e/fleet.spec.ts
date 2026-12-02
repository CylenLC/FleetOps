import { mkdir } from 'node:fs/promises'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'

const ownerPassword = 'FleetOps-Demo-2026!'
const driverPassword = 'FleetOps-Driver-2026!'
const workingPassword = 'E2E-FleetOps-Driver!'
const path = (page: Page, route: string) => page.goto('/#/pages/' + route)
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const input = (page: Page, name: string) => page.locator(`[aria-label="${name}"]`).locator('input, textarea')
const fill = (page: Page, name: string, text: string) => input(page, name).fill(text)
async function login(page: Page, account: string, password: string) {
  await path(page, 'common/login')
  await fill(page, '账号', account)
  await fill(page, '密码', password)
  await button(page, '登录').click()
  await expect(page).toHaveURL(account === 'demo-owner' ? /owner\/home/ : /driver\/home/)
}
async function logout(page: Page) {
  await button(page, '我的').click()
  await button(page, '退出登录').click()
  await expect(button(page, '登录')).toBeVisible()
}
async function lookup(page: Page, name: string, search: string) {
  await page.getByText('请选择' + name, { exact: true }).click()
  const sheet = page.locator('.sheet')
  await sheet.locator(`[aria-label="搜索${name}"] input`).fill(search)
  await sheet.getByRole('button', { name: '搜索', exact: true }).click()
  await sheet.getByText(search, { exact: true }).click()
}
const image = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAADQAAAAkCAIAAABJzI4nAAAAVUlEQVR4nM3OQQEAIBCAMKSaUYxicRvcV5Zga99DlYRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmL8DkwfNSgFxrWLI1AAAAABJRU5ErkJggg==',
  'base64',
)

test('真实页面：老板和司机首页、图表及截图', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', e => errors.push(e.message))
  await login(page, 'demo-owner', ownerPassword)
  const output = process.env.FLEETOPS_SCREENSHOTS
  if (output) {
    await mkdir(output, { recursive: true })
    await page.screenshot({ path: join(output, 'owner-dashboard.png'), animations: 'disabled', scale: 'css' })
  }
  await button(page, '经营分析 ›').click()
  await expect(page.getByText('收支与结余走势', { exact: true })).toBeVisible()
  const canvas = page.locator('#fleet-trend canvas')
  await expect.poll(async () => canvas.evaluate(element => {
    const chart = element as HTMLCanvasElement
    const data = chart.getContext('2d')?.getImageData(0, 0, chart.width, chart.height).data
    return data?.some((value, i) => i % 4 === 1 && value > 50 && value < 200)
  })).toBeTruthy()
  if (output) await page.screenshot({ path: join(output, 'owner-analytics.png'), animations: 'disabled', fullPage: true, scale: 'css' })
  await button(page, '返回').click()
  await logout(page)
  await login(page, 'demo-driver1', driverPassword)
  await expect(page.getByText('沪B·62816', { exact: true }).first()).toBeVisible()
  await expect(button(page, '记一笔费用')).toBeEnabled()
  if (output) await page.screenshot({ path: join(output, 'driver-home.png'), animations: 'disabled', scale: 'css' })
  expect(errors).toEqual([])
})

test('真实页面：建档、司机加油上传、直接入账及报销、运输收款和单车对账', async ({ page }) => {
  const plate = '沪A' + String(Date.now()).slice(-5)
  const username = 'e2e-driver-' + Date.now().toString(36)
  await login(page, 'demo-owner', ownerPassword)
  await button(page, '车辆').click()
  await button(page, '新增车辆').click()
  await fill(page, '车牌号', plate)
  await button(page, '确认保存').click()
  await expect(page).toHaveURL(/owner\/vehicles/)
  await button(page, '我的').click()
  await page.getByRole('button', { name: /司机管理/ }).click()
  await button(page, '新增司机').click()
  await fill(page, '姓名', username)
  await fill(page, '联系电话', '13934201836')
  await fill(page, '登录账号', username)
  await fill(page, '初始密码', workingPassword)
  await button(page, '确认保存').click()
  await expect(button(page, '分配车辆')).toBeVisible()
  await button(page, '分配车辆').click()
  await lookup(page, '车辆', plate)
  await button(page, '确认保存').click()
  await expect(page).toHaveURL(/detail\?kind=drivers/)
  await expect(page.getByText(plate, { exact: true }).first()).toBeVisible()
  await button(page, '返回').click()
  await button(page, '返回').click()
  await logout(page)
  await login(page, username, workingPassword)
  await expect(page.getByText(plate, { exact: true }).first()).toBeVisible()
  await button(page, '记一笔费用').click()
  await lookup(page, '费用类别', '加油费')
  await fill(page, '加油量（升）', '120')
  await fill(page, '燃油单价（元/升）', '7.2')
  await expect(input(page, '实际金额（元）')).toHaveValue('864.00')
  const selectable = page.waitForEvent('filechooser')
  await button(page, '从相册选取').click()
  await (await selectable).setFiles({ name: 'receipt.png', mimeType: 'image/png', buffer: image })
  await expect(button(page, '预览凭证')).toBeVisible()
  await expect(button(page, '提交 ¥864.00 加油费')).toBeEnabled()
  await button(page, '提交 ¥864.00 加油费').click()
  await expect(page.getByText('¥864.00', { exact: true }).first()).toBeVisible()
  await logout(page)
  await login(page, 'demo-owner', ownerPassword)
  await button(page, '报销').click()
  const proofDownload = page.waitForResponse(response => response.status() === 200 &&
    /\/api\/v1\/attachments\/[a-f\d-]{36}$/.test(response.url()))
  await page.getByRole('button', { name: new RegExp('加油费.*' + username) }).click()
  await expect(button(page, '预览凭证')).toBeVisible()
  expect((await proofDownload).headers()['content-type']).toMatch(/^image\//)
  await expect(button(page, '确认报销 ¥864.00')).toBeVisible()
  await button(page, '确认报销 ¥864.00').click()
  await fill(page, '报销方式', '银行转账')
  await button(page, '确认保存').click()
  await expect(page.getByText('报销记录', { exact: true })).toBeVisible()
  await button(page, '返回').click()
  await button(page, '首页').click()
  await button(page, '录入费用').click()
  await lookup(page, '车辆', plate)
  await lookup(page, '费用类别', '维修费')
  await fill(page, '实际金额（元）', '1200')
  await button(page, '确认费用').click()
  await expect(page).toHaveURL(/owner\/home/)
  await button(page, '录入收入').click()
  await fill(page, '运输业务编号', 'E2E-' + plate)
  await lookup(page, '车辆', plate)
  await lookup(page, '客户', '华东供应链')
  await fill(page, '基础运费（元）', '5000')
  await button(page, '确认保存').click()
  await expect(page).toHaveURL(/owner\/home/)
  await button(page, '账单').click()
  await page.getByRole('button', { name: new RegExp('华东供应链.*' + plate) }).click()
  await button(page, '登记收款').click()
  await fill(page, '收款金额（元）', '3000')
  await fill(page, '收款方式', '银行转账')
  await fill(page, '收款凭据编号', 'E2E-PAY1')
  await button(page, '确认收款').click()
  await expect(page.getByText('部分收款', { exact: true })).toBeVisible()
  await expect(page.getByText('¥2,000.00', { exact: true })).toBeVisible()
  await button(page, '登记收款').click()
  await expect(input(page, '收款金额（元）')).toHaveValue('2000.00')
  await fill(page, '收款方式', '银行转账')
  await fill(page, '收款凭据编号', 'E2E-PAY2')
  await button(page, '确认收款').click()
  await expect(page.locator('.pill').getByText('已收款', { exact: true })).toBeVisible()
  await button(page, '返回').click()
  await button(page, '车辆').click()
  await fill(page, '搜索车牌', plate)
  await button(page, '搜索').click()
  await page.getByRole('button', { name: new RegExp(plate) }).click()
  await expect(page.locator('.figures').getByText('¥2,064.00', { exact: true })).toBeVisible()
  await expect(page.getByText('¥2,936.00', { exact: true })).toBeVisible()
  await button(page, '返回').click()
  await logout(page)
  await login(page, username, workingPassword)
  await button(page, '报销').click()
  await expect(page.getByText('¥864.00', { exact: true }).first()).toBeVisible()
  await expect(page.getByText('银行转账', { exact: false })).toBeVisible()
})

test('停车快捷入口的显示类别、提交类别和凭条一致', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 })
  await login(page, 'demo-driver1', driverPassword)
  await button(page, '停车').click()
  await expect(page.getByText('停车费', { exact: true })).toBeVisible()
  await fill(page, '实际金额（元）', '23.45')
  await button(page, '提交 ¥23.45 停车费').click()
  const row = page.getByRole('button', { name: /停车费.*23.45/ }).first()
  await expect(row).toContainText('待报销')
  await row.click()
  await expect(page.locator('.big-title')).toHaveText('停车费')
  await expect(page.locator('.amount')).toHaveText('¥23.45')
  await expect(page.getByRole('button', { name: /处理历史/ })).toBeVisible()
})

test('司机首页请求失败后可原地重试', async ({ page }) => {
  await page.route('**/api/v1/stats/driver', route => route.abort(), { times: 1 })
  await login(page, 'demo-driver1', driverPassword)
  await button(page, '重试').click()
  await expect(button(page, '停车')).toBeEnabled()
})

test('经营分析保留周期，费用与车辆明细承接真实范围', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 700 })
  await login(page, 'demo-owner', ownerPassword)
  await button(page, '本季度').click()
  await expect(page.getByText('结余走势')).toBeVisible()
  await button(page, '经营分析 ›').click()
  await expect(button(page, '本季度')).toHaveClass(/selected/)
  const chart = page.locator('#fleet-trend canvas')
  await expect(chart).toBeVisible()
  const bounds = await chart.boundingBox()
  expect(bounds).toBeTruthy()
  await page.locator('#fleet-trend').tap({ position: { x: bounds!.width - 25, y: bounds!.height / 2 } })
  await expect(page.locator('.selection')).toBeVisible()
  if (process.env.FLEETOPS_SCREENSHOTS) await page.locator('.trend').screenshot({ path: join(process.env.FLEETOPS_SCREENSHOTS, 'trend-selection-320.png'), animations:'disabled', scale:'css' })
  await page.locator('.selection').getByRole('button', { name: /^费用 ¥/ }).click()
  await expect(page).toHaveURL(/owner\/bills.*kind=expenses.*start=.*end=/)
  await expect(page.getByText(/已入账费用/)).toBeVisible()
  await button(page, '返回').click()
  await page.locator('.composition-row').first().click()
  await expect(page).toHaveURL(/owner\/bills.*category_id=/)
  await expect(page.getByText(/已入账费用/)).toBeVisible()
  await expect(page.locator('.ledger-row').first()).toBeVisible()
  if (process.env.FLEETOPS_SCREENSHOTS) await page.screenshot({
    path: join(process.env.FLEETOPS_SCREENSHOTS, 'ledger-drilldown-320.png'), animations: 'disabled', scale: 'css',
  })
  await button(page, '返回').click()
  await page.getByText('按经营结余排序').click()
  await page.locator('uni-picker-view').getByText('运输收入', { exact: true }).click()
  await page.locator('.uni-picker-action-confirm:visible').click()
  await expect(page.getByText('按运输收入排序')).toBeVisible()
  const incomeRows = await page.locator('.vehicle-result .bar-label').filter({ hasText: /^收入/ }).allTextContents()
  expect(incomeRows.length).toBeGreaterThan(1)
  const incomeAmounts = incomeRows.map(text => Number(text.replace(/[^0-9.]/g, '')))
  expect(incomeAmounts).toEqual([...incomeAmounts].sort((a, b) => b - a))
  await page.locator('.vehicle-result').first().click()
  await expect(page).toHaveURL(/common\/detail.*kind=vehicles.*period=quarter/)
  await expect(page.getByText('单车经营')).toBeVisible()
  await expect(button(page, '本季度')).toHaveClass(/selected/)
  await expect(page.getByText('待收运费', { exact: true })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320)
  if (process.env.FLEETOPS_SCREENSHOTS) await page.screenshot({
    path: join(process.env.FLEETOPS_SCREENSHOTS, 'vehicle-report-320.png'), fullPage: true, animations: 'disabled', scale: 'css',
  })
  await button(page, '返回').click()
  await button(page, '自定义').click()
  const customRequest = page.waitForResponse(response => response.url().includes('/stats/dashboard?period=custom') && response.ok())
  await button(page, '应用日期').click()
  const custom = await (await customRequest).json()
  await expect(page.locator('.summary')).toContainText(custom.start === custom.end ? custom.start : custom.start + ' 至 ' + custom.end)
})

test('窄屏图表区分负结余、真实零值与无流水，支持横向滑动', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 700 })
  const auth = await page.request.post('/api/v1/auth/login', { data: { username: 'demo-owner', password: ownerPassword } })
  expect(auth.ok()).toBeTruthy()
  const headers = { Authorization: 'Bearer ' + (await auth.json()).access_token }
  async function newVehicle(prefix: string) {
    const response = await page.request.post('/api/v1/vehicles', { headers, data: { plate: prefix + String(Date.now()).slice(-5) } })
    expect(response.ok()).toBeTruthy()
    return response.json()
  }
  const vehicle = await newVehicle('沪测')
  const zeroVehicle = await newVehicle('沪零')
  const idleVehicle = await newVehicle('沪闲')
  const catalog = await page.request.get('/api/v1/categories', { headers })
  const categories = (await catalog.json()).items
  const repair = categories.find((row: { code: string }) => row.code === 'repair')
  const shanghai = new Date(Date.now() + 8 * 3600_000)
  const first = new Date(Date.UTC(shanghai.getUTCFullYear(), shanghai.getUTCMonth() - 1, 1))
  const day = first.toISOString().slice(0, 10)
  async function addExpense(vehicleId: number, categoryId: number, amount: number) {
    const expense = await page.request.post('/api/v1/expenses', {
      headers: { ...headers, 'Idempotency-Key': crypto.randomUUID() },
      data: { vehicle_id: vehicleId, category_id: categoryId, amount_fen: amount, occurred_on: day, payment: 'company', submit: true },
    })
    expect(expense.ok()).toBeTruthy()
  }
  await addExpense(vehicle.id, repair.id, 100_000_000_000)
  const customerResponse = await page.request.get('/api/v1/customers', { headers })
  const customer = (await customerResponse.json()).items[0]
  const income = await page.request.post('/api/v1/incomes', {
    headers: { ...headers, 'Idempotency-Key': crypto.randomUUID() },
    data: { reference:'VIZ-ZERO', vehicle_id:zeroVehicle.id, customer_id:customer.id, trip_date:day, base_fen:100_000 },
  })
  expect(income.ok()).toBeTruthy()
  for (const [index, item] of categories.slice(0, 9).entries()) {
    await addExpense(zeroVehicle.id, item.id, index === 0 ? 99_992 : 1)
  }

  await login(page, 'demo-owner', ownerPassword)
  const vehiclePage = 'common/detail?kind=vehicles&id=' + vehicle.id
  await path(page, vehiclePage + '&period=custom&start=' + day + '&end=' + day)
  const plot = page.locator('#vehicle-trend')
  const canvas = plot.locator('canvas')
  await expect(plot).toBeVisible()
  await expect.poll(async () => canvas.evaluate(element => {
    const chart = element as HTMLCanvasElement
    const pixels = chart.getContext('2d')?.getImageData(0, 0, chart.width, chart.height).data
    if (!pixels) return false
    let expensePixels = 0
    let incomePixels = 0
    let pixelsBelowZero = 0
    for (let i = 0; i < pixels.length; i += 4) {
      if (pixels[i] === 54 && pixels[i + 1] === 116 && pixels[i + 2] === 103) incomePixels++
      if (pixels[i] !== 173 || pixels[i + 1] !== 102 || pixels[i + 2] !== 71) continue
      expensePixels++
      if (Math.floor(i / 4 / chart.width) > chart.height * .46) pixelsBelowZero++
    }
    return expensePixels > 0 && incomePixels === 0 && pixelsBelowZero === 0
  })).toBe(true)
  await plot.tap()
  await expect(page.locator('.selection')).toContainText('−¥1,000,000,000.00')
  await expect(page.locator('.selection').getByRole('button', { name:'收入 ¥0.00' })).toBeVisible()
  const screenshotDir = process.env.FLEETOPS_VIZ_SCREENSHOTS
  if (screenshotDir) await page.locator('.trend').screenshot({ path: join(screenshotDir, 'negative-single-320.png'), scale:'css' })

  await button(page, '上月').click()
  await expect(plot).toBeVisible()
  await expect(page.locator('.selection')).toHaveCount(0)
  await plot.scrollIntoViewIfNeeded()
  const bounds = await plot.boundingBox()
  expect(bounds).toBeTruthy()
  const session = await page.context().newCDPSession(page)
  const y = Math.round(bounds!.y + bounds!.height / 2)
  const from = Math.round(bounds!.x + 48)
  const to = Math.round(bounds!.x + bounds!.width - 16)
  await session.send('Input.dispatchTouchEvent', { type:'touchStart', touchPoints:[{ x:from, y }] })
  await session.send('Input.dispatchTouchEvent', { type:'touchMove', touchPoints:[{ x:from + 40, y }] })
  await session.send('Input.dispatchTouchEvent', { type:'touchMove', touchPoints:[{ x:to, y }] })
  await session.send('Input.dispatchTouchEvent', { type:'touchEnd', touchPoints:[] })
  await session.detach()
  await expect(page.locator('.selection').getByRole('button', { name:'费用 ¥0.00' })).toBeVisible()
  await expect(page.locator('.selection').getByRole('button', { name:'收入 ¥0.00' })).toBeVisible()
  await expect(page.locator('.selected-range')).not.toContainText(day)
  if (screenshotDir) await page.locator('.trend').screenshot({ path: join(screenshotDir, 'zero-selection-month-320.png'), scale:'css' })

  const yearStart = new Date(first)
  yearStart.setUTCFullYear(yearStart.getUTCFullYear() - 1)
  await page.setViewportSize({ width: 430, height: 850 })
  await path(page, vehiclePage + '&period=custom&start=' + yearStart.toISOString().slice(0, 10) + '&end=' + day)
  await page.reload()
  await expect(page.locator('.trend')).toContainText('按月')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(430)
  if (screenshotDir) await page.locator('.trend').screenshot({ path: join(screenshotDir, 'year-430.png'), scale:'css' })

  await button(page, '本月').click()
  await expect(page.getByText('此期间暂无经营流水')).toBeVisible()
  await expect(page.getByText('此期间暂无已入账费用')).toBeVisible()
  await expect(plot).toHaveCount(0)

  await path(page, 'owner/analysis?period=last_month')
  await page.reload()
  const negative = page.locator('.vehicle-result').filter({ hasText:vehicle.plate })
  const zero = page.locator('.vehicle-result').filter({ hasText:zeroVehicle.plate })
  const idle = page.locator('.vehicle-result').filter({ hasText:idleVehicle.plate })
  await expect(negative).toContainText('负结余')
  await expect(negative.locator('.balance-bar')).toHaveCSS('left', '0px')
  await expect(zero).toContainText('零结余')
  await expect(zero.locator('.zero-point')).toBeVisible()
  await expect(idle).toContainText('无经营数据')
  await expect(idle.locator('.balance-track')).toHaveCount(0)
  if (screenshotDir) await negative.screenshot({ path: join(screenshotDir, 'negative-vehicle-430.png'), scale:'css' })
  await zero.click()
  await expect(page.locator('.composition-row')).toHaveCount(8)
  await button(page, '展开其余 1 类').click()
  await expect(page.locator('.composition-row')).toHaveCount(9)
  await expect(page.locator('.composition-row').last()).toContainText('<0.1%')
})
