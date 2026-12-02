<script setup lang="ts">
import { computed, ref } from 'vue'
import FleetIcon from './FleetIcon.vue'
import { divergingWidth } from '../utils/chart'
import { money, openPage, type RecordData } from '../utils/domain'
import { percent, signedMoney, type Report, type VehicleResult } from '../utils/report'

const props = defineProps<{ report: Report; context: RecordData; limited?: boolean }>()
const options = [
  { label: '经营结余', key: 'balance_fen' }, { label: '运输收入', key: 'income_fen' },
  { label: '经营费用', key: 'expense_fen' }, { label: '结余率', key: 'balance_rate_bps' },
] as const
const sort = ref(0)
const max = computed(() => props.report.rankings.reduce((value, row) => Math.max(value, row.income_fen, row.expense_fen), 1))
const largestBalance = computed(() => props.report.rankings.reduce((value, row) => Math.max(value, Math.abs(row.balance_fen)), 0))
const anyActivity = computed(() => props.report.rankings.some(row => row.has_activity))
const vehicles = computed(() => {
  const key = options[sort.value].key
  return [...props.report.rankings].sort((a, b) => Number(b.has_activity) - Number(a.has_activity)
    || (b[key] ?? -Infinity) - (a[key] ?? -Infinity) || a.plate.localeCompare(b.plate))
})
function state(row: VehicleResult) {
  if (!row.has_activity) return '无经营数据'
  if (row.balance_fen < 0) return '负结余'
  return row.balance_fen === 0 ? '零结余' : '正结余'
}
</script>

<template>
  <view class="vehicle-performance">
    <view class="between">
      <view><text class="title">车辆经营对比</text><text v-if="limited" class="small subtle"> · 筛选范围</text></view>
      <picker :range="options.map(item => item.label)" :value="sort" @change="sort = Number($event.detail.value)">
        <view class="text-link sort-control">按{{ options[sort].label }}排序 <FleetIcon name="chevron-down" :size="13" /></view>
      </picker>
    </view>
    <view v-if="anyActivity" class="between small subtle shared-scale">
      <text>同尺度 · 元</text><text>结余零线居中</text>
    </view>
    <view v-if="!vehicles.length" class="empty">此范围暂无车辆</view>
    <button v-for="row in vehicles" :key="row.vehicle_id" role="button" class="vehicle-result" hover-class="viz-row-feedback"
      @click="openPage('common/detail', { kind:'vehicles', id:row.vehicle_id, ...context })">
      <view class="between vehicle-name">
        <view class="grow"><view class="strong plate">{{ row.plate }}</view><text v-if="row.brand || row.model" class="small subtle">{{ row.brand }} {{ row.model }}</text></view>
        <view class="right">
          <view v-if="row.has_activity" class="number result-amount" :class="{ negative:row.balance_fen < 0 }">{{ signedMoney(row.balance_fen) }}</view>
          <view class="small" :class="row.balance_fen < 0 ? 'negative' : 'subtle'">{{ state(row) }}</view>
        </view>
        <FleetIcon name="chevron-right" :size="14" />
      </view>
      <template v-if="row.has_activity">
        <view class="balance-track" aria-hidden="true">
          <view class="balance-bar" :class="{ negative:row.balance_fen < 0 }" :style="divergingWidth(row.balance_fen, largestBalance)" />
          <view class="zero-line" />
          <view v-if="row.balance_fen === 0" class="zero-point" />
        </view>
        <view class="between bar-label"><text>收入</text><text class="number">¥{{ money(row.income_fen) }}</text></view>
        <view class="bar-track"><view class="income" :style="{ width: 100 * row.income_fen / max + '%' }" /></view>
        <view class="between bar-label"><text>费用</text><text class="number">¥{{ money(row.expense_fen) }}</text></view>
        <view class="bar-track"><view class="cost" :style="{ width: 100 * row.expense_fen / max + '%' }" /></view>
        <view class="between small subtle vehicle-meta">
          <text>待收运费 <text class="number">¥{{ money(row.outstanding_fen) }}</text></text>
          <text>结余率 <text class="number">{{ percent(row.balance_rate_bps) }}</text></text>
        </view>
      </template>
    </button>
  </view>
</template>

<style scoped>
.vehicle-result { width:100%; text-align:left; border-top:1px solid var(--line); padding:12px 0; min-height:56px; }
.vehicle-name { gap:8px; }
.plate { font-size:16px; overflow-wrap:anywhere; }
.result-amount { font-size:17px; }
.sort-control { color:var(--mark); }
.shared-scale { min-height:26px; }
.bar-label { font-size:13px; margin:5px 0 1px; }
.balance-track { position:relative; height:10px; margin:8px 0; }
.balance-track,.bar-track { background:var(--chart-track); border-radius:2px; }
.bar-track { height:5px; }
.bar-track view { height:100%; border-radius:1px; }
.income,.balance-bar { background:var(--chart-income); }
.cost { background:var(--chart-cost); }
.balance-bar { height:6px; top:2px; position:absolute; border-radius:2px; }
.balance-bar.negative { background:var(--chart-negative); }
.negative { color:var(--chart-negative); }
.zero-line { width:1px; height:10px; position:absolute; left:50%; top:0; background:var(--chart-zero); }
.zero-point { position:absolute; left:50%; top:50%; width:6px; height:6px; transform:translate(-50%,-50%); border-radius:50%; background:var(--chart-balance); }
.vehicle-meta { flex-wrap:wrap; gap:4px 9px; margin-top:9px; }
</style>
