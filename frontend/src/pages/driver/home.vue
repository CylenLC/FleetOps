<script setup lang="ts">
import { ref } from 'vue'
import { onPullDownRefresh, onShow } from '@dcloudio/uni-app'
import { api } from '../../api/http'
import AppShell from '../../components/AppShell.vue'
import EmptyState from '../../components/EmptyState.vue'
import ExpenseRow from '../../components/ExpenseRow.vue'
import { requireRole } from '../../stores/auth'
import { errorMessage, labels, money, openPage, type RecordData } from '../../utils/domain'

const shortcuts = [{ code: 'fuel', name: '加油' }, { code: 'repair', name: '维修' }, { code: 'parking', name: '停车' }, { code: 'toll', name: '过路费' }]
function expense(code?: string) { openPage('common/form', { kind: 'expenses', code }) }
const data = ref<RecordData>()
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
        <view class="vehicle-sheet"><view class="between"><text class="field-label">当前驾驶车辆</text><text class="small subtle">{{ labels[data.vehicle?.status] }}</text></view>
          <view class="plate driver-plate">{{ data.vehicle?.plate || '未分配车辆' }}</view>
          <view v-if="data.vehicle" class="subtle small">{{ [data.vehicle.brand, data.vehicle.model].filter(Boolean).join(' · ') }}</view>
        </view>
        <button role="button" class="btn primary entry" :disabled="!data.vehicle" @click="expense()">记一笔费用</button>
        <view class="quick-expenses"><button v-for="item in shortcuts" :key="item.code" role="button" :disabled="!data.vehicle" @click="expense(item.code)">{{ item.name }}</button></view>
        <button role="button" class="between progress-line" @click="openPage('driver/reimbursements', { tab:'pending' })"><text>我的待报销</text><text class="number">¥{{ money(data.pending_reimbursement_fen) }} ›</text></button>
        <text v-if="!data.vehicle" class="subtle">请联系老板分配车辆后登记费用。</text>
        <view class="card">
          <view class="between"><text class="title">最近费用</text><button role="button" class="btn compact" @click="openPage('driver/records')">全部记录</button></view>
          <ExpenseRow v-for="row in data.recent.slice(0, 3)" :key="row.id" :row="row" show-date />
          <view v-if="!data.recent.length" class="empty">还没有费用记录</view>
        </view>
      </template>
    </view>
  </AppShell>
</template>
<style scoped>
.vehicle-sheet { border-top:2px solid var(--ink); padding:12px 0 0; }
.driver-plate { font-size:28px; margin:10px 0 5px; }
.entry { width:100%; min-height:52px; font-size:18px; }
.quick-expenses { display:flex; border-bottom:1px solid var(--line); margin-top:-12px; }
.quick-expenses button { flex:1; min-height:44px; color:var(--mark); font-weight:600; }
.progress-line { min-height:48px; font-size:15px; text-align:left; }
</style>
