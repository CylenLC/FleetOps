export type Role = 'owner' | 'driver'
export type Id = number
export type RecordData = Record<string, any>
export interface User {
  id: Id
  username: string
  name: string
  role: Role
  driver_id: Id | null
  phone: string | null
  wechat_bound: boolean
}
export interface PageData<T = RecordData> {
  items: T[]
  total: number
  page: number
  limit: number
}
export const labels: Record<string, string> = {
  active: '运营中', repair: '维修中', inactive: '停运',
  driver: '司机个人垫付', company: '公司直接支付', fuel_card: '公司油卡支付', etc: '公司 ETC 支付',
  draft: '草稿', pending: '待审核', approved: '已入账', post_expense: '提交入账', rejected: '已驳回', revoked: '已撤销',
  none: '无需报销', reimb_pending: '待报销', reimb_paid: '已报销',
  unpaid: '未收款', partial: '部分收款', paid: '已收款',
  submit: '提交审核', approve: '审核通过', reject: '审核驳回', owner_confirm: '老板直接确认',
  reimburse: '确认报销', reverse_payment: '更正报销付款', revoke: '撤销费用',
}
export const tones: Record<string, string> = {
  active: 'good', approved: 'good', reimb_paid: 'good', paid: 'good', approve: 'good',
  repair: 'wait', pending: 'wait', reimb_pending: 'wait', partial: 'wait', unpaid: 'wait',
  rejected: 'bad', revoked: 'bad', reject: 'bad', revoke: 'bad',
}
export function expenseIcon(code?: string) {
  if (code && ['fuel', 'repair', 'parking', 'toll', 'maintenance', 'tires'].includes(code)) return code
  return 'records'
}

export function groupByDay(rows: RecordData[], dateKey: 'occurred_on' | 'trip_date' | 'paid_on') {
  const groups = new Map<string, RecordData[]>()
  for (const row of rows) {
    const day = row[dateKey]
    const group = groups.get(day)
    if (group) group.push(row)
    else groups.set(day, [row])
  }
  return Array.from(groups, ([day, rows]) => ({ day, rows }))
}

export const paymentOptions = ['driver', 'company', 'fuel_card', 'etc']
export const expenseStates = ['draft', 'approved', 'rejected', 'revoked']
export const receiptStates = ['unpaid', 'partial', 'paid']
export const reimburseStates = ['none', 'pending', 'paid']
export function reimburseLabel(state: string) {
  return state === 'none' ? 'none' : 'reimb_' + state
}
export function money(fen: number | undefined) {
  if (fen === undefined) return '—'
  const absolute = Math.abs(fen)
  const units = String(Math.floor(absolute / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, ',')
  return (fen < 0 ? '-' : '') + units + '.' + String(absolute % 100).padStart(2, '0')
}
export function yuanInput(fen: number | undefined) {
  return fen === undefined ? '' : (fen / 100).toFixed(2)
}
export function fen(value: string | number | undefined) {
  const entry = String(value ?? '').trim()
  if (!/^\d{1,10}(\.\d{1,2})?$/.test(entry)) return null
  const [units, decimals = ''] = entry.split('.')
  const parsed = Number(units) * 100 + Number(decimals.padEnd(2, '0'))
  return parsed <= 100_000_000_000 ? parsed : null
}
function milli(value: string | undefined) {
  if (!value || !/^\d{1,6}(\.\d{1,3})?$/.test(value)) return null
  const [whole, remainder = ''] = value.split('.')
  const parsed = Number(whole) * 1000 + Number(remainder.padEnd(3, '0'))
  return parsed > 0 && parsed <= 100_000_000 ? parsed : null
}
export function calculatedFuel(liters: string | undefined, price: string | undefined) {
  const volume = milli(liters)
  const unit = milli(price)
  if (volume === null || unit === null) return null
  // Inputs have three decimal places. Split the product to stay within safe integer arithmetic.
  const quotient = Math.floor(volume / 10_000)
  const remainder = volume % 10_000
  const amount = quotient * unit + Math.floor((remainder * unit + 5000) / 10_000)
  return amount > 0 && amount <= 100_000_000_000 ? amount : null
}
export function businessToday(clock = new Date()) {
  return new Date(clock.getTime() + 8 * 3600_000).toISOString().slice(0, 10)
}
export function localTime(value: string | undefined) {
  if (!value) return ''
  const date = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(value) ? value : value + 'Z')
  return new Date(date.getTime() + 8 * 3600_000).toISOString().slice(0, 16).replace('T', ' ')
}
export function opKey() {
  return Date.now().toString(36) + '-' + Math.random().toString(36).slice(2) + '-' + Math.random().toString(36).slice(2)
}
export function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : '操作失败，请重试'
}
export function openPage(page: string, query: Record<string, string | number | undefined> = {}) {
  const params = Object.entries(query).filter(([, value]) => value !== undefined)
    .map(([key, value]) => encodeURIComponent(key) + '=' + encodeURIComponent(String(value))).join('&')
  uni.navigateTo({ url: '/pages/' + page + (params ? '?' + params : '') })
}
export function goHome(role: Role) {
  uni.reLaunch({ url: '/pages/' + role + '/home' })
}
