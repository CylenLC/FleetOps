<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { onLoad, onPullDownRefresh, onReachBottom, onShow } from '@dcloudio/uni-app'
import { api } from '../../api/http'
import AppShell from '../../components/AppShell.vue'
import EmptyState from '../../components/EmptyState.vue'
import LedgerList from '../../components/LedgerList.vue'
import { requireRole } from '../../stores/auth'
import { errorMessage, money, type RecordData } from '../../utils/domain'
const tabs = [{ key: 'pending', label: '待审核' }, { key: 'pending_pay', label: '待报销' }, { key: 'history', label: '报销历史' }]
const tab = ref('pending')
const ledger = ref<InstanceType<typeof LedgerList>>()
const drivers = ref<RecordData[]>([])
const driver = ref<number>()
const busy = ref(false)
const error = ref('')
const kind = computed(() => tab.value === 'history' ? 'reimbursements' : 'expenses')
const scope = computed(() => tab.value === 'pending' ? { status: 'pending' } : tab.value === 'pending_pay'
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
  <AppShell title="审批" tab="approvals">
    <view class="page-content stack">
      <view class="big-title">费用审核与报销</view>
      <view class="filters"><button role="button" v-for="item in tabs" :key="item.key" class="filter" :class="{ selected: tab === item.key }" @click="tab = item.key">{{ item.label }}</button></view>
      <view v-if="tab === 'pending_pay'" class="card">
        <view class="between"><text class="title">按司机查看待报销</text><button role="button" v-if="driver" class="btn compact" @click="driver = undefined">查看全部</button></view>
        <EmptyState :busy="busy" :error="error" :empty="!drivers.length" message="暂无待报销司机" @retry="loadDrivers" />
        <button role="button" v-for="item in drivers" :key="item.driver_id" class="row driver-row" :class="{ accent: driver === item.driver_id }" @click="driver = item.driver_id">
          <text class="strong grow">{{ item.driver_name }} · {{ item.count }} 笔</text><text class="number">¥{{ money(item.amount_fen) }}</text>
        </button>
      </view>
      <LedgerList ref="ledger" :kind="kind" :scope="scope" owner />
    </view>
  </AppShell>
</template>
<style scoped>.driver-row { width: 100%; }</style>
