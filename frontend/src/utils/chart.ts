import type { Bucket } from './report'

export const chartColors = {
  income: '#367467',
  cost: '#ad6647',
  balance: '#354b58',
  positive: '#367467',
  negative: '#a34c4b',
  grid: '#eae7e0',
  zero: '#aaa398',
  secondary: '#676e70',
  reference: '#8d8172',
  paper: '#fbfaf7',
} as const

const categoryPalette = ['#527b6c', '#aa634c', '#716d91', '#9b763e', '#587487', '#8d606e', '#6d794f', '#a97150']
const standardColors: Record<string, number> = { fuel: 0, repair: 1, toll: 4, parking: 3, maintenance: 2, tires: 6 }
export function categoryColor(id: number, code?: string) {
  return categoryPalette[(code && standardColors[code] !== undefined ? standardColors[code] : id % categoryPalette.length)]
}

export function categoryShare(basisPoints: number, amount: number) {
  if (amount > 0 && basisPoints < 5) return '<0.1%'
  return (Math.round(basisPoints / 10) / 10).toFixed(1) + '%'
}

export type TrendKey = 'income_fen' | 'expense_fen' | 'balance_fen'
export const trendKeys = ['income_fen', 'expense_fen', 'balance_fen'] as const
export function trendValue(point: Bucket, key: TrendKey): number | null {
  const amount = point[key]
  return typeof amount === 'number' && Number.isFinite(amount) ? amount : null
}

export function chartHeight(count: number, compact: boolean) {
  if (compact) return count <= 2 ? 82 : 100
  if (count <= 2) return count === 1 ? 114 : 135
  return count <= 6 ? 155 : count <= 16 ? 174 : 190
}

export function amountAxis(points: Bucket[], compact: boolean) {
  let low = 0
  let high = 0
  for (const point of points) {
    for (const key of compact ? ['balance_fen'] as const : trendKeys) {
      const value = trendValue(point, key)
      if (value !== null) {
        low = Math.min(low, value)
        high = Math.max(high, value)
      }
    }
  }
  const magnitude = Math.max(-low, high)
  const unit = magnitude >= 10_000_000_000 ? { divisor: 10_000_000_000, label: '亿元' }
    : magnitude >= 1_000_000 ? { divisor: 1_000_000, label: '万元' }
    : magnitude >= 100_000 ? { divisor: 100_000, label: '千元' }
    : { divisor: 100, label: '元' }
  if (magnitude === 0) return { ...unit, min: 0, max: 1, ticks: [{ value: 0, label: '0' }] }

  low /= unit.divisor
  high /= unit.divisor
  const rawStep = (high - low) / (compact ? 2 : 4)
  const power = 10 ** Math.floor(Math.log10(rawStep))
  const step = Math.max(0.01 / (unit.divisor / 100), ([1, 2, 2.5, 5, 10].find(n => n >= rawStep / power) ?? 10) * power)
  const first = Math.floor(low / step + 1e-10)
  const last = Math.ceil(high / step - 1e-10)
  const digits = Math.min(8, Math.max(0, -Math.floor(Math.log10(step))) + (Math.abs(step / power - 2.5) < 1e-9 ? 1 : 0))
  const ticks = Array.from({ length: last - first + 1 }, (_, index) => {
    const value = (first + index) * step
    return { value, label: String(Number(value.toFixed(digits))) }
  })
  return { ...unit, min: first * step, max: last * step, ticks }
}

export function trendLayout(points: Bucket[], width: number, compact: boolean) {
  const height = chartHeight(points.length, compact)
  const axis = amountAxis(points, compact)
  const left = Math.max(24, ...axis.ticks.map(tick => 10 + 6 * tick.label.length))
  const right = width - 7
  const top = 10
  const bottom = height - 23
  const slot = Math.max(1, right - left) / Math.max(1, points.length)
  const gap = Math.min(5, Math.max(1, slot * .09))
  const barWidth = Math.max(1, Math.min(points.length === 1 ? 50 : 36, (slot * .77 - gap) / 2))
  const x = (index: number) => left + (index + .5) * slot
  const y = (units: number) => top + (axis.max - units) / (axis.max - axis.min) * (bottom - top)
  return { axis, left, right, top, bottom, slot, barWidth, gap, x, y, zero: y(0) }
}

export function dateLabels(points: Bucket[], grain: string, width: number) {
  if (!points.length) return []
  const crossesYear = points[0].start.slice(0, 4) !== points[points.length - 1].end.slice(0, 4)
  const labelWidth = crossesYear && grain !== 'month' ? 57 : 44
  const count = Math.min(points.length, Math.max(2, Math.floor(width / labelWidth)), grain === 'day' ? 6 : 7)
  return Array.from({ length: count }, (_, position) => {
    const index = count === 1 ? 0 : Math.round(position * (points.length - 1) / (count - 1))
    const point = points[index]
    const label = grain === 'month' ? point.date.slice(2, 7) : point.start.slice(crossesYear ? 2 : 5)
    return { index, label: label.replace(/-/g, '.') }
  })
}

export function divergingWidth(value: number, largest: number) {
  const width = largest > 0 ? 50 * Math.abs(value) / largest : 0
  return { width: width + '%', left: (value < 0 ? 50 - width : 50) + '%' }
}
