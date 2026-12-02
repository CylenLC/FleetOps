<script setup lang="ts">
import { ref, watch } from 'vue'
import BusinessChart from './BusinessChart.vue'
import { money, type RecordData } from '../utils/domain'
import { openLedger, rangeText, signedMoney, type Bucket, type Report } from '../utils/report'
const props = defineProps<{ id: string; report: Report; scope?: RecordData; compact?: boolean }>()
const selected = ref<Bucket>()
watch(() => props.report, () => { selected.value = undefined })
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
    <BusinessChart :id="id" :points="report.trend" :compact="compact" @select="selected = $event" />
    <view v-if="selected" class="selection">
      <view class="small subtle selected-range">{{ rangeText(selected.start, selected.end) }}</view>
      <view class="between selection-balance">
        <text class="small subtle">经营结余</text>
        <text class="number" :class="{ danger:selected.balance_fen < 0 }">{{ signedMoney(selected.balance_fen) }}</text>
      </view>
      <view class="grid-two">
        <button role="button" class="selection-action" @click="openLedger('incomes', selected, scope)">收入 ¥{{ money(selected.income_fen) }} ›</button>
        <button role="button" class="selection-action" @click="openLedger('expenses', selected, scope)">费用 ¥{{ money(selected.expense_fen) }} ›</button>
      </view>
    </view>
  </view>
</template>

<style scoped>
.trend { display:flex; flex-direction:column; gap:8px; }
.income-key { background:var(--chart-income); }
.cost-key { background:var(--chart-cost); }
.balance-key { display:inline-block; width:11px; height:2px; background:var(--chart-balance); vertical-align:middle; }
.selection { background:var(--wash); padding:9px 12px 0; border-left:2px solid var(--line); }
.selected-range { margin-bottom:4px; }
.selection-balance .number { overflow-wrap:anywhere; text-align:right; }
.selection-action { min-height:44px; text-align:left; overflow-wrap:anywhere; color:var(--mark); font-size:13px; }
</style>
