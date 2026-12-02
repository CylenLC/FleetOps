<script setup lang="ts">
import { computed } from 'vue'
import { money } from '../utils/domain'
import { percent, rangeText, signedMoney, type Report } from '../utils/report'
const props = defineProps<{ report: Report; proportion?: boolean; compact?: boolean }>()
const sum = computed(() => props.report.income_fen + props.report.expense_fen)
const share = computed(() => sum.value ? 100 * props.report.income_fen / sum.value : 0)
const comparisons = computed(() => {
  const options = [
    { key: 'income_fen', label: '收入' },
    { key: 'expense_fen', label: '费用' },
    { key: 'balance_fen', label: '结余' },
  ] as const
  return props.compact ? options.slice(-1) : options
})
</script>

<template>
  <view class="summary" :class="{ compact }">
    <view class="between"><text class="small subtle">{{ rangeText(report.start, report.end) }}</text></view>
    <view class="between totals">
      <view class="grow"><view class="small subtle">经营结余</view><view class="number money-total net" :class="{ danger:report.balance_fen < 0 }">{{ signedMoney(report.balance_fen).replace(/^\+/, '') }}</view></view>
      <view class="right rate"><view class="small subtle">结余率</view><text class="number">{{ percent(report.balance_rate_bps) }}</text></view>
    </view>
    <view v-if="proportion && sum" class="proportion" aria-hidden="true">
      <view class="income-fill" :style="{ width: share + '%' }" /><view class="cost-fill" :style="{ width: (100 - share) + '%' }" />
    </view>
    <view class="between figures">
      <view><view class="small subtle"><text class="dot income-fill" /> 运输收入</view><text class="number">¥{{ money(report.income_fen) }}</text></view>
      <view class="right"><view class="small subtle"><text class="dot cost-fill" /> 经营费用</view><text class="number">¥{{ money(report.expense_fen) }}</text></view>
    </view>
    <view v-if="report.comparison" class="comparison">
      <view class="small subtle">对比 {{ rangeText(report.comparison.start, report.comparison.end) }}</view>
      <view class="deltas">
        <view v-for="item in comparisons" :key="item.key"><text class="small subtle">{{ item.label }}</text><text class="small number">{{ signedMoney(report[item.key] - report.comparison[item.key]) }}</text></view>
      </view>
    </view>
  </view>
</template>

<style scoped>
.summary { display:flex; flex-direction:column; gap:12px; }
.summary.compact { gap:8px; }
.compact .comparison { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:3px 8px; }
.compact .deltas { margin:0; }
.totals { align-items:flex-end; }
.net { font-size:clamp(24px, 7vw, 36px); line-height:1.25; overflow-wrap:anywhere; }
.rate { flex:none; max-width:43%; padding-bottom:3px; overflow-wrap:anywhere; }
.figures { align-items:flex-start; }
.figures > view { min-width:0; overflow-wrap:anywhere; }
.figures .number { font-size:16px; }
.proportion { display:flex; height:6px; overflow:hidden; border-radius:2px; }
.income-fill { background:var(--chart-income); }
.cost-fill { background:var(--chart-cost); }
.comparison { border-top:1px solid var(--line); padding-top:8px; }
.deltas { display:flex; justify-content:space-between; flex-wrap:wrap; gap:4px 10px; margin-top:3px; }
.deltas > view { display:flex; flex-wrap:wrap; gap:4px; min-width:0; }
</style>
