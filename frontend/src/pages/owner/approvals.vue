<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { onLoad, onPullDownRefresh, onReachBottom, onShow } from '@dcloudio/uni-app'
import { api } from '../../api/http'
import AppShell from '../../components/AppShell.vue'
import EmptyState from '../../components/EmptyState.vue'
import LedgerList from '../../components/LedgerList.vue'
import { requireRole } from '../../stores/auth'
import { errorMessage, money, type RecordData } from '../../utils/domain'
const tabs = [{ key: 'pending_pay', label: '待报销' }, { key: 'history', label: '报销历史' }]
const tab = ref('pending_pay')
const ledger = ref<InstanceType<typeof LedgerList>>()
const drivers = ref<RecordData[]>([])
const driver = ref<number>()
const showDrivers = ref(false)
const selectedDriver = computed(() => drivers.value.find(item => item.driver_id === driver.value))
const pendingTotal = computed(() => drivers.value.reduce((sum, item) => sum + item.amount_fen, 0))
function chooseDriver(id?: number) {
  driver.value = id
  showDrivers.value = false
}
const busy = ref(false)
const error = ref('')
const kind = computed(() => tab.value === 'history' ? 'reimbursements' : 'expenses')
const scope = computed(() => tab.value === 'pending_pay'
  ? { reimbursement: 'pending', driver_id: driver.value } : undefined)
onLoad(query => { if (query?.tab === 'pending_pay') tab.value = 'pending_pay' })
async function loadDrivers() {
  if (tab.value !== 'pending_pay') return
  busy.value = true
  error.value = ''
  try { drivers.value = (await api('/stats/reimbursements')).items } catch (e) { error.value = errorMessage(e) }
  finally { busy.value = false }
}
async function refresh() {
  if (requireRole('owner')) await Promise.all([ledger.value?.refresh(), loadDrivers()])
  uni.stopPullDownRefresh()
}
watch(tab, () => { driver.value = undefined; void loadDrivers() })
onShow(refresh)
onPullDownRefresh(refresh)
onReachBottom(() => ledger.value?.next())
</script>
<template>
  <AppShell title="司机报销" tab="approvals">
    <view class="page-content stack">
      <view class="filters"><button role="button" v-for="item in tabs" :key="item.key" class="filter" :class="{ selected: tab === item.key }" @click="tab = item.key">{{ item.label }}</button></view>
      <view v-if="tab === 'pending_pay'" class="driver-scope">
        <button role="button" class="between driver-filter" @click="showDrivers = !showDrivers">
          <text>{{ selectedDriver?.driver_name || '全部司机' }} {{ showDrivers ? '▴' : '▾' }}</text>
          <text class="number">¥{{ money(selectedDriver?.amount_fen ?? pendingTotal) }}</text>
        </button>
        <EmptyState :busy="busy" :error="error" :empty="!drivers.length" message="暂无待报销司机" @retry="loadDrivers" />
        <template v-if="showDrivers">
          <button role="button" class="row driver-row" @click="chooseDriver()">全部司机</button>
        <button role="button" v-for="item in drivers" :key="item.driver_id" class="row driver-row" :class="{ accent: driver === item.driver_id }" @click="chooseDriver(item.driver_id)">
          <text class="strong grow">{{ item.driver_name }} · {{ item.count }} 笔</text><text class="number">¥{{ money(item.amount_fen) }}</text>
        </button>
        </template>
      </view>
      <LedgerList ref="ledger" :kind="kind" :scope="scope" owner />
    </view>
  </AppShell>
</template>
<style scoped>.driver-scope { border-bottom:1px solid var(--line); padding:0 0 5px; } .driver-filter { min-height:44px; width:100%; } .driver-row { width: 100%; }</style>
