<script setup lang="ts">
import VehicleIdentity from '../../components/VehicleIdentity.vue'
import FleetIcon from '../../components/FleetIcon.vue'
import { computed, ref } from 'vue'
import { onPullDownRefresh, onShow } from '@dcloudio/uni-app'
import { api } from '../../api/http'
import AppShell from '../../components/AppShell.vue'
import EmptyState from '../../components/EmptyState.vue'
import ExpenseRow from '../../components/ExpenseRow.vue'
import { requireRole } from '../../stores/auth'
import { errorMessage, groupByDay, money, openPage, type RecordData } from '../../utils/domain'

const shortcuts = [{ code: 'fuel', name: '加油' }, { code: 'repair', name: '维修' }, { code: 'parking', name: '停车' }, { code: 'toll', name: '过路费' }]
function expense(code?: string) { openPage('common/form', { kind: 'expenses', code }) }
const data = ref<RecordData>()
const recentDays = computed(() => groupByDay(data.value?.recent.slice(0, 3) || [], 'occurred_on'))
const busy = ref(false)
const error = ref('')
async function load() {
  if (!requireRole('driver')) return
  busy.value = true
  error.value = ''
  try { data.value = await api('/stats/driver') } catch (e) { error.value = errorMessage(e) }
  finally { busy.value = false; uni.stopPullDownRefresh() }
}
onShow(load)
onPullDownRefresh(load)
</script>
<template>
  <AppShell title="我的费用" tab="home">
    <view class="page-content stack">
      <EmptyState :busy="busy && !data" :error="error" @retry="load" />
      <template v-if="data">
        <VehicleIdentity class="current-vehicle" context="当前驾驶车辆" :plate="data.vehicle?.plate"
          :brand="data.vehicle?.brand" :model="data.vehicle?.model" :status="data.vehicle?.status" />
        <view class="expense-actions">
          <button role="button" class="btn primary entry" :disabled="!data.vehicle" @click="expense()"><FleetIcon name="plus" :size="19" inverse />记一笔费用</button>
          <view class="quick-expenses">
            <button v-for="item in shortcuts" :key="item.code" role="button" class="shortcut" :disabled="!data.vehicle" @click="expense(item.code)">
              <FleetIcon :name="item.code" :size="23" accent /><text>{{ item.name }}</text>
            </button>
          </view>
        </view>
        <button role="button" class="progress-line between" @click="openPage('driver/reimbursements', { tab:'pending' })">
          <text class="grow">我的待报销</text><text class="number">¥{{ money(data.pending_reimbursement_fen) }}</text><FleetIcon name="chevron-right" :size="15" />
        </button>
        <text v-if="!data.vehicle" class="subtle">请联系老板分配车辆后登记费用。</text>
        <view class="recent">
          <view class="between"><text class="title">最近费用</text><button role="button" class="text-link" @click="openPage('driver/records')">全部记录<FleetIcon name="chevron-right" :size="14" /></button></view>
          <view v-for="group in recentDays" :key="group.day" class="journal-day">
            <view class="day-heading">{{ group.day }}</view>
            <ExpenseRow v-for="row in group.rows" :key="row.id" :row="row" :hide-plate="row.vehicle_id === data.vehicle?.id" />
          </view>
          <view v-if="!data.recent.length" class="empty">还没有费用记录</view>
        </view>
      </template>
    </view>
  </AppShell>
</template>
<style scoped>
.current-vehicle { padding: 4px 0 6px; }
.entry { width: 100%; min-height: 49px; font-size: 16px; }
.expense-actions { display: flex; flex-direction: column; gap: 8px; }
.quick-expenses { display: flex; }
.shortcut { flex: 1; min-width: 0; min-height: 59px; display: flex; align-items: center; justify-content: center; flex-direction: column; gap: 5px; font-size: 13px; white-space: nowrap; border-radius: 5px; }
.shortcut:active { background: var(--wash); }
.progress-line { min-height: 49px; width:100%; border-top:1px solid var(--line); border-bottom:1px solid var(--line); text-align:left; gap: 7px; }
.progress-line .number { color: var(--waiting); font-size: 17px; }
.recent { margin-top: -2px; }
.recent .day-heading { padding-top: 4px; }
</style>
