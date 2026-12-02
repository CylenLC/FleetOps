import { computed, ref } from 'vue'
import { api } from '../api/http'
import { businessToday, errorMessage, money, openPage, type RecordData } from './domain'

export const periods = [
  { key: 'month', name: '本月' }, { key: 'last_month', name: '上月' },
  { key: 'quarter', name: '本季度' }, { key: 'year', name: '本年' }, { key: 'custom', name: '自定义' },
] as const
export type Period = typeof periods[number]['key'] | 'all'
export type Range = { start: string; end: string }
export type Figures = { income_fen: number; expense_fen: number; balance_fen: number; balance_rate_bps: number | null }
export type Bucket = Range & Omit<Figures, 'balance_rate_bps'> & { date: string }
export type VehicleResult = Figures & {
  vehicle_id: number; plate: string; brand: string; model: string; outstanding_fen: number; has_activity: boolean
}
export type CategoryResult = { id: number; name: string; code?: string; amount_fen: number; share_bps: number }
export type Report = Figures & {
  start: string | null; end: string | null; grain: string; trend: Bucket[];
  comparison: (Range & Figures) | null;
  rankings: VehicleResult[]; categories: CategoryResult[];
  outstanding_fen: number; pending_reimbursement_fen: number; vehicle_count: number; running_vehicle_count: number;
  backlog?: { outstanding_fen: number; pending_reimbursement_fen: number }
}
export function periodQuery(query?: Record<string, string | undefined>, fallback: Period = 'month'): Period {
  const match = periods.find(item => item.key === query?.period)
  return query?.period === 'all' ? 'all' : match?.key ?? fallback
}
export function rangeText(start?: string | null, end?: string | null) {
  if (!start || !end) return '全部日期'
  return start === end ? start : start + ' 至 ' + end
}
export function percent(bps: number | null) {
  return bps === null ? '—' : (bps / 100).toLocaleString('zh-CN', { maximumFractionDigits: 2 }) + '%'
}
export function signedMoney(fen: number) {
  return (fen > 0 ? '+' : fen < 0 ? '−' : '') + '¥' + money(Math.abs(fen))
}
export function openLedger(kind: 'incomes' | 'expenses', range: { start: string | null; end: string | null },
                           dimensions: RecordData = {}, options: RecordData = {}) {
  openPage('owner/bills', {
    kind, report: '1', start: range.start ?? undefined, end: range.end ?? undefined,
    vehicle_id: dimensions.vehicle_id, driver_id: dimensions.driver_id,
    category_id: kind === 'expenses' ? dimensions.category_id : undefined,
    vehicleName: dimensions.vehicleName, driverName: dimensions.driverName,
    categoryName: kind === 'expenses' ? dimensions.categoryName : undefined, ...options,
  })
}
export function useReport(scope: () => RecordData = () => ({}), fallback: Period = 'month') {
  const period = ref<Period>(fallback)
  const applied = ref<{ period: Period; start?: string; end?: string }>({ period: fallback })
  const appliedScope = ref<RecordData>({})
  const data = ref<Report>()
  const busy = ref(false)
  const error = ref('')
  const range = ref<Range>({ start: businessToday().slice(0, 8) + '01', end: businessToday() })
  const context = computed(() => ({ ...applied.value }))
  let sequence = 0

  function init(query?: Record<string, string | undefined>) {
    period.value = periodQuery(query, fallback)
    if (period.value === 'custom' && query?.start && query?.end) {
      range.value = { start: query.start, end: query.end }
      applied.value = { period: 'custom', ...range.value }
    } else {
      if (period.value === 'custom') period.value = fallback
      applied.value = { period: period.value }
    }
  }
  async function load(query = applied.value) {
    const ticket = ++sequence
    const dimensions = scope()
    const { vehicleName, driverName, categoryName, ...filters } = dimensions
    busy.value = true
    error.value = ''
    try {
      const result = await api<Report>('/stats/dashboard', 'GET', { ...query, ...filters })
      if (ticket === sequence) {
        data.value = result
        applied.value = query
        appliedScope.value = dimensions
      }
    } catch (e) {
      if (ticket === sequence) error.value = errorMessage(e)
    } finally {
      if (ticket === sequence) busy.value = false
    }
  }
  function choose(value: Period) {
    period.value = value
    if (value !== 'custom') void load({ period: value })
  }
  function apply() {
    if (period.value === 'custom') {
      const { start, end } = range.value
      if (!start || !end || start > end || end > businessToday()) {
        error.value = '请选择截至今天的有效日期范围'
        return
      }
      void load({ period: 'custom', start, end })
    } else void load({ period: period.value })
  }
  return { data, busy, error, period, range, context, appliedScope, init, load, choose, apply }
}
