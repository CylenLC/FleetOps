import assert from 'node:assert/strict'
import test from 'node:test'
import { amountAxis, categoryColor, categoryShare, chartHeight, dateLabels, divergingWidth, trendLayout, trendValue } from '../src/utils/chart.ts'
import type { Bucket } from '../src/utils/report'

function point(date: string, income: number, expense: number): Bucket {
  return { date, start: date, end: date, income_fen: income, expense_fen: expense, balance_fen: income - expense }
}

test('sparse and dense chart layouts adapt without changing measured amounts', () => {
  const single = [point('2026-01-01', 100_000, 20_000)]
  const double = [...single, point('2026-01-02', 0, 0)]
  const month = Array.from({ length:31 }, (_, i) => point('2026-01-' + String(i + 1).padStart(2, '0'), 500_000, 250_000))
  assert.ok(chartHeight(single.length, false) < chartHeight(double.length, false))
  assert.ok(chartHeight(double.length, false) < chartHeight(month.length, false))
  assert.ok(trendLayout(single, 290, false).barWidth > trendLayout(month, 290, false).barWidth)
  const labels = dateLabels(month, 'day', 265)
  assert.ok(labels.length <= 6)
  assert.deepEqual([labels[0].index, labels.at(-1)?.index], [0, 30])
  assert.equal(amountAxis(single, false).label, '千元')
})

test('signed axis, real zero, missing values and extreme amounts retain distinct geometry', () => {
  const loss = point('2026-01-01', 0, 100_000_000_000)
  const plot = trendLayout([loss], 280, false)
  assert.equal(plot.axis.label, '亿元')
  assert.ok(plot.zero > plot.top && plot.zero < plot.bottom)
  assert.ok(plot.y(loss.expense_fen / plot.axis.divisor) < plot.zero)
  assert.ok(plot.y(loss.balance_fen / plot.axis.divisor) > plot.zero)
  assert.ok(plot.axis.ticks.some(tick => tick.value === 0 && tick.label === '0'))
  assert.equal(trendValue(loss, 'income_fen'), 0)
  assert.equal(trendValue({ ...loss, income_fen: Number.NaN }, 'income_fen'), null)
  const zero = amountAxis([point('2026-01-01', 0, 0)], false)
  assert.deepEqual(zero.ticks, [{ value: 0, label: '0' }])
  assert.ok(Number.isFinite(trendLayout([], 280, false).zero))
  assert.equal(amountAxis([point('2026-01-01', 1, 0)], false).ticks.at(-1)?.label, '0.01')
  assert.deepEqual(divergingWidth(-25, 50), { left: '25%', width: '25%' })
  assert.deepEqual(divergingWidth(25, 50), { left: '50%', width: '25%' })
  assert.deepEqual(divergingWidth(0, 0), { left: '50%', width: '0%' })
})

test('category colors stay stable and shares retain precision suitable for scanning', () => {
  assert.equal(categoryColor(1, 'fuel'), categoryColor(200, 'fuel'))
  assert.notEqual(categoryColor(1, 'repair'), categoryColor(1, 'fuel'))
  assert.equal(categoryShare(3422, 3422), '34.2%')
  assert.equal(categoryShare(15, 1), '0.2%')
  assert.equal(categoryShare(0, 1), '<0.1%')
  assert.equal(categoryShare(0, 0), '0.0%')
})
