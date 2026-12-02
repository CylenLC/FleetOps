<script setup lang="ts">
import { computed, ref } from 'vue'
import { onLoad, onPullDownRefresh, onShow } from '@dcloudio/uni-app'
import AppShell from '../../components/AppShell.vue'
import EmptyState from '../../components/EmptyState.vue'
import ExpenseComposition from '../../components/ExpenseComposition.vue'
import OperatingSummary from '../../components/OperatingSummary.vue'
import ReportPeriods from '../../components/ReportPeriods.vue'
import ReportTrend from '../../components/ReportTrend.vue'
import SearchSelect from '../../components/SearchSelect.vue'
import VehiclePerformance from '../../components/VehiclePerformance.vue'
import { requireRole } from '../../stores/auth'
import { type RecordData } from '../../utils/domain'
import { useReport } from '../../utils/report'

const showDimensions = ref(false)
const dimensions = ref<RecordData>({})
const names = ref<Record<string, string>>({})
const dimensionOptions = [
  { id: 'vehicle_id', label: '车辆', endpoint: '/vehicles', labelKey: 'plate' },
  { id: 'driver_id', label: '司机', endpoint: '/drivers', labelKey: 'name' },
  { id: 'category_id', label: '费用分类', endpoint: '/categories', labelKey: 'name' },
]
const requestedScope = ref<RecordData>({})
const { data, busy, error, period, range, context, appliedScope, init, load, choose, apply } = useReport(() => requestedScope.value)
const appliedObject = computed(() => [appliedScope.value.vehicleName, appliedScope.value.driverName, appliedScope.value.categoryName].filter(Boolean).join(' · '))
const vehicleContext = computed(() => ({ ...context.value, driver_id: appliedScope.value.driver_id,
  category_id: appliedScope.value.category_id, driverName: appliedScope.value.driverName, categoryName: appliedScope.value.categoryName }))
function applyFilters(reset = false) {
  if (reset) { dimensions.value = {}; names.value = {} }
  requestedScope.value = Object.fromEntries(Object.entries(dimensions.value).filter(([, value]) => value != null))
  for (const [key, label] of [['vehicle_id', 'vehicleName'], ['driver_id', 'driverName'], ['category_id', 'categoryName']]) {
    if (names.value[key]) requestedScope.value[label] = names.value[key]
  }
  apply()
}
async function refresh() {
  if (requireRole('owner')) await load()
  uni.stopPullDownRefresh()
}
onLoad(init)
onShow(refresh)
onPullDownRefresh(refresh)
</script>

<template>
  <AppShell title="经营分析" back>
    <view class="page-content stack">
      <view class="between"><text class="folio-title">经营报表</text><text v-if="data" class="small subtle">{{ data.running_vehicle_count }} / {{ data.vehicle_count }} 辆运营</text></view>
      <ReportPeriods :period="period" v-model:range="range" :busy="busy" @choose="choose" @apply="apply" />
      <view class="between">
        <text class="small subtle">{{ appliedObject }}</text>
        <button role="button" class="text-link" @click="showDimensions = !showDimensions">{{ showDimensions ? '收起筛选' : '筛选车辆、司机和费用' }}</button>
      </view>
      <view v-if="showDimensions" class="stack">
        <view v-for="item in dimensionOptions" :key="item.id" class="field"><text class="field-label">{{ item.label }}</text>
          <SearchSelect v-model="dimensions[item.id]" :selected="names[item.id]" :endpoint="item.endpoint" :title="item.label" :label-key="item.labelKey" optional @selected="names[item.id] = $event" />
        </view>
        <view class="grid-two"><button role="button" class="btn outline compact" @click="applyFilters(true)">清除筛选</button><button role="button" class="btn primary compact" @click="applyFilters()">应用筛选</button></view>
      </view>
      <text v-if="appliedScope.category_id" class="small subtle">费用分类仅筛选支出</text>
      <EmptyState :busy="busy" :error="error" @retry="apply" />
      <template v-if="data && !busy">
        <OperatingSummary :report="data" />
        <ReportTrend class="card" id="fleet-trend" :report="data" :scope="appliedScope" />
        <ExpenseComposition class="card" :report="data" :scope="appliedScope" />
        <VehiclePerformance class="card" :report="data" :context="vehicleContext" :limited="Boolean(Object.keys(appliedScope).length)" />
      </template>
    </view>
  </AppShell>
</template>
