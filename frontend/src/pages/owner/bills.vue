<script setup lang="ts">
import { computed, ref } from 'vue'
import { onLoad, onPullDownRefresh, onReachBottom, onShow } from '@dcloudio/uni-app'
import AppShell from '../../components/AppShell.vue'
import LedgerList from '../../components/LedgerList.vue'
import { requireRole } from '../../stores/auth'
import { openPage, type RecordData } from '../../utils/domain'
import { rangeText } from '../../utils/report'
const kind = ref<'incomes' | 'expenses'>('incomes')
const outstanding = ref(false)
const reportFilters = ref<RecordData>()
const fromReport = ref(false)
const scope = computed(() => {
  const filters = reportFilters.value
  const dates = filters ? { start: filters.start, end: filters.end, vehicle_id: filters.vehicle_id, driver_id: filters.driver_id } : {}
  if (kind.value === 'incomes') return { ...dates, status: outstanding.value ? 'outstanding' : undefined }
  return { ...dates, status: filters ? 'approved' : undefined,
    category_id: filters?.category_id, reimbursement: filters?.reimbursement }
})
const scopeTitle = computed(() => {
  const report = reportFilters.value
  if (!report) return ''
  const description = kind.value === 'expenses' ? (report.reimbursement ? '待报销费用' : '已入账费用') : '运输收入'
  const object = [report.vehicleName || (report.vehicle_id ? '所选车辆' : ''), report.driverName,
    kind.value === 'expenses' ? report.categoryName : ''].filter(Boolean).join(' · ')
  return [rangeText(report.start, report.end), object, description].filter(Boolean).join(' · ')
})
const ledger = ref<InstanceType<typeof LedgerList>>()
onLoad(query => {
  if (query?.kind === 'expenses') kind.value = 'expenses'
  else outstanding.value = query?.outstanding === '1'
  if (query?.report !== '1') return
  fromReport.value = true
  reportFilters.value = { start: query.start, end: query.end, vehicleName: query.vehicleName,
    driverName: query.driverName, categoryName: query.categoryName,
    vehicle_id: Number(query.vehicle_id) || undefined, driver_id: Number(query.driver_id) || undefined,
    category_id: Number(query.category_id) || undefined, reimbursement: query.reimbursement === 'pending' ? 'pending' : undefined }
})
async function refresh() { if (requireRole('owner')) await ledger.value?.refresh(); uni.stopPullDownRefresh() }
onShow(refresh)
onPullDownRefresh(refresh)
onReachBottom(() => ledger.value?.next())
</script>
<template>
  <AppShell title="账单" tab="bills" :back="fromReport">
    <view class="page-content stack">
      <view class="between bills-tools">
        <view class="filters">
          <button role="button" class="filter" :class="{ selected: kind === 'incomes' }" @click="kind = 'incomes'; outstanding = false">运输收入</button>
          <button role="button" class="filter" :class="{ selected: kind === 'expenses' }" @click="kind = 'expenses'; outstanding = false">经营费用</button>
        </view>
        <button role="button" class="btn primary compact add-bill" @click="openPage('common/form', { kind })">{{ kind === 'incomes' ? '录入收入' : '录入费用' }}</button>
      </view>
      <button v-if="kind === 'incomes'" role="button" class="filter outstanding" :class="{ selected: outstanding }" @click="outstanding = !outstanding">只看待收款</button>
      <view v-if="reportFilters" class="between report-range">
        <text class="small subtle grow">{{ scopeTitle }}</text>
        <button role="button" class="text-link" @click="reportFilters = undefined; outstanding = false">清除范围</button>
      </view>
      <LedgerList ref="ledger" :kind="kind" :scope="scope" owner />
    </view>
  </AppShell>
</template>

<style scoped>
.report-range { border-left:2px solid var(--line); padding-left:10px; }
.bills-tools { border-bottom:1px solid var(--line); }
.add-bill { flex:none; white-space:nowrap; }
.outstanding { align-self:flex-start; min-height:44px; font-size:13px; }
</style>
