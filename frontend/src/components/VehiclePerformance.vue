<script setup lang="ts">
import { computed, ref } from 'vue'
import FleetIcon from './FleetIcon.vue'
import { money, openPage, type RecordData } from '../utils/domain'
import { percent, signedMoney, type Report, type VehicleResult } from '../utils/report'

const props = defineProps<{ report: Report; context: RecordData; limited?: boolean }>()
const options = [
  { label: '经营结余', key: 'balance_fen' }, { label: '运输收入', key: 'income_fen' },
  { label: '经营费用', key: 'expense_fen' }, { label: '结余率', key: 'balance_rate_bps' },
] as const
const sort = ref(0)
const max = computed(() => props.report.rankings.reduce((value, row) => Math.max(value, row.income_fen, row.expense_fen), 1))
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
  <view>
    <view class="between"><text class="title">车辆经营对比</text>
      <picker :range="options.map(item => item.label)" :value="sort" @change="sort = Number($event.detail.value)">
        <view class="text-link">按{{ options[sort].label }}排序 ▾</view>
      </picker>
    </view>
    <view class="small subtle">{{ limited ? '同尺度 · 当前筛选范围' : '所有车辆使用同一条形尺度' }}</view>
    <view v-if="!vehicles.length" class="empty">此范围暂无车辆</view>
    <button v-for="row in vehicles" :key="row.vehicle_id" role="button" class="vehicle-result"
      @click="openPage('common/detail', { kind:'vehicles', id:row.vehicle_id, ...context })">
      <view class="between vehicle-name">
        <view class="grow"><view class="strong">{{ row.plate }}</view><text v-if="row.brand || row.model" class="small subtle">{{ row.brand }} {{ row.model }}</text></view>
        <text class="small" :class="row.balance_fen < 0 ? 'danger' : 'subtle'">{{ state(row) }}</text><FleetIcon name="chevron-right" :size="14" />
      </view>
      <template v-if="row.has_activity">
        <view class="between bar-label"><text>收入</text><text class="number">¥{{ money(row.income_fen) }}</text></view>
        <view class="bar-track"><view class="income" :style="{ width: 100 * row.income_fen / max + '%' }" /></view>
        <view class="between bar-label"><text>费用</text><text class="number">¥{{ money(row.expense_fen) }}</text></view>
        <view class="bar-track"><view class="cost" :style="{ width: 100 * row.expense_fen / max + '%' }" /></view>
        <view class="between vehicle-balance">
          <text class="small subtle">结余 <text class="number" :class="{ danger:row.balance_fen < 0 }">{{ signedMoney(row.balance_fen) }}</text></text>
          <text class="small subtle">结余率 <text class="number">{{ percent(row.balance_rate_bps) }}</text></text>
        </view>
        <view class="between small subtle"><text>待收运费</text><text class="number">¥{{ money(row.outstanding_fen) }}</text></view>
      </template>
    </button>
  </view>
</template>

<style scoped>
.vehicle-result { width:100%; text-align:left; border-top:1px solid var(--line); padding:11px 0 13px; min-height:56px; }
.vehicle-name { margin-bottom:7px; }
.bar-label { font-size:13px; margin-top:5px; }
.bar-track { height:5px; background:var(--wash); }
.bar-track view { height:100%; border-radius:1px; }
.income { background:var(--chart-income); }
.cost { background:var(--chart-cost); }
.vehicle-balance { flex-wrap:wrap; gap:4px 12px; margin:8px 0 4px; }
</style>
