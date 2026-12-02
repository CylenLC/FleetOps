<script setup lang="ts">
import { computed, ref } from 'vue'
import BusinessChart from './BusinessChart.vue'
import FleetIcon from './FleetIcon.vue'
import { businessToday, money, type RecordData } from '../utils/domain'
import { trendValue, type TrendKey } from '../utils/chart'
import { openLedger, rangeText, signedMoney, type Bucket, type Report } from '../utils/report'
const props = defineProps<{ id: string; report: Report; scope?: RecordData; compact?: boolean }>()
const today = businessToday()
const points = computed(() => props.report.trend.map(point => point.start <= today && point.end > today
  ? { ...point, end:today }
  : point))
const selected = ref<Bucket>()
const fields = [{ key:'income_fen', kind:'incomes', label:'收入' }, { key:'expense_fen', kind:'expenses', label:'费用' }] as const
function bucketAmount(bucket: Bucket, key: TrendKey) {
  const value = trendValue(bucket, key)
  return value === null ? '—' : '¥' + money(value)
}
</script>

<template>
  <view class="trend report-appear">
    <view class="between">
      <text class="title">{{ compact ? '结余走势' : '收支与结余走势' }}</text>
      <text class="small subtle">{{ { day:'按日', week:'按周', month:'按月' }[report.grain] }}</text>
    </view>
    <view v-if="!compact && report.trend.length" class="small subtle legend">
      <text><text class="dot income-key" /> 收入</text><text><text class="dot cost-key" /> 费用</text><text><text class="balance-key" /> 结余</text>
    </view>
    <BusinessChart :id="id" :points="points" :grain="report.grain" :compact="compact" @select="selected = $event" />
    <view v-if="selected" class="selection">
      <view class="between small subtle selected-range"><text>{{ rangeText(selected.start, selected.end) }}</text><text v-if="selected.end === today">截至今天</text></view>
      <view class="between selection-balance">
        <text class="small subtle">经营结余</text>
        <text class="number" :class="{ danger:selected.balance_fen < 0 }">{{ trendValue(selected, 'balance_fen') === null ? '—' : signedMoney(selected.balance_fen) }}</text>
      </view>
      <view class="grid-two">
        <button v-for="item in fields" :key="item.key" role="button" class="selection-action"
          :aria-label="item.label + ' ' + bucketAmount(selected, item.key)" :disabled="trendValue(selected, item.key) === null"
          @click="openLedger(item.kind, selected, scope)">
          <view class="between"><text>{{ item.label }}</text><FleetIcon name="chevron-right" :size="12" /></view>
          <text class="number">{{ bucketAmount(selected, item.key) }}</text>
        </button>
      </view>
    </view>
  </view>
</template>

<style scoped>
.trend { display:flex; flex-direction:column; gap:5px; }
.income-key { background:var(--chart-income); }
.cost-key { background:var(--chart-cost); }
.balance-key { display:inline-block; width:11px; height:2px; background:var(--chart-balance); vertical-align:middle; }
.selection { background:var(--wash); padding:9px 12px 0; border-left:2px solid var(--line); }
.selected-range { margin-bottom:4px; flex-wrap:wrap; gap:2px 8px; }
.selection-balance .number { overflow-wrap:anywhere; text-align:right; }
.selection-action { min-height:48px; text-align:left; overflow-wrap:anywhere; color:var(--mark); font-size:12px; }
.selection-action .number { display:block; line-height:1.35; }
</style>
