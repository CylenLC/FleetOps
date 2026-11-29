<script setup lang="ts">
import { ref } from 'vue'
import { onPullDownRefresh, onShow } from '@dcloudio/uni-app'
import { api } from '../../api/http'
import AppShell from '../../components/AppShell.vue'
import EmptyState from '../../components/EmptyState.vue'
import ExpenseRow from '../../components/ExpenseRow.vue'
import StatusPill from '../../components/StatusPill.vue'
import { requireRole, useAuth } from '../../stores/auth'
import { categoryIcon, errorMessage, money, openPage, type RecordData } from '../../utils/domain'

const auth = useAuth()
const data = ref<RecordData>()
const busy = ref(false)
const error = ref('')
const shortcuts = [{ code: 'fuel', name: '加油费' }, { code: 'repair', name: '维修费' }, { code: 'toll', name: '过路费' },
  { code: 'maintenance', name: '保养费' }, { code: 'parking', name: '停车费' }, { code: 'other', name: '其他费用' }]
function add(code?: string, camera?: boolean) {
  openPage('common/form', { kind: 'expenses', code, camera: camera ? '1' : undefined })
}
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
  <AppShell title="智慧车队" subtitle="FleetOps" tab="home">
    <view class="page-content stack">
      <view class="big-title">{{ auth.user?.name }}，你好</view>
      <EmptyState :busy="busy && !data" :error="error" @retry="load" />
      <template v-if="data">
        <view class="vehicle-hero">
          <view class="between"><view class="flex"><uni-icons aria-hidden="true" type="flag" size="18" color="#c7e5d2" /><text>当前驾驶车辆</text></view><StatusPill v-if="data.vehicle" :value="data.vehicle.status" /></view>
          <view class="plate">{{ data.vehicle?.plate || '未分配车辆' }}</view>
          <view class="subtle-hero">{{ data.vehicle ? [data.vehicle.brand, data.vehicle.model].filter(Boolean).join(' · ') : '请联系老板分配车辆后登记费用' }}</view>
        </view>
        <view class="card driver-metrics">
          <view><text class="small subtle">本月累计上报</text><view class="number">¥{{ money(data.month_submitted_fen) }}</view></view>
          <view><text class="small subtle">待审核</text><view class="number warn">{{ data.pending_expenses }} 笔</view></view>
          <view><text class="small subtle">待报销</text><view class="number accent">¥{{ money(data.pending_reimbursement_fen) }}</view></view>
        </view>
        <view class="card stack">
          <view class="title">登记费用</view>
          <button role="button" class="btn primary camera" :disabled="!data.vehicle" @click="add(undefined, true)"><uni-icons aria-hidden="true" type="camera" size="23" color="#fff" />拍照添加费用</button>
          <view class="expense-shortcuts">
            <button role="button" v-for="item in shortcuts" :key="item.code" class="shortcut" :disabled="!data.vehicle" @click="add(item.code)">
              <view class="icon-box"><uni-icons aria-hidden="true" :type="categoryIcon[item.code]" size="23" color="#28694f" /></view><text>{{ item.name }}</text>
            </button>
          </view>
        </view>
        <view class="card">
          <view class="between"><view class="title">最近费用</view><button role="button" class="btn compact" @click="openPage('driver/records')">查看全部</button></view>
          <ExpenseRow v-for="row in data.recent" :key="row.id" :row="row" />
          <view v-if="!data.recent.length" class="empty">还没有费用记录</view>
        </view>
      </template>
    </view>
  </AppShell>
</template>
<style scoped>
.vehicle-hero { background: #144936; color: #d6ece0; border-radius: 18px; padding: 16px 18px; }
.plate { color: #fff; font-size: 29px; font-weight: 800; letter-spacing: .5px; margin: 5px 0 1px; }
.subtle-hero { color: #c5dece; min-height: 17px; font-size: 12px; }
.driver-metrics { display: grid; grid-template-columns: 1.15fr .7fr 1fr; gap: 6px; padding: 11px 12px; }
.driver-metrics .number { font-size: 15px; overflow-wrap: anywhere; }
.camera { min-height: 53px; font-size: 16px; }
.expense-shortcuts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.shortcut { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px; background: #f2f7f3; border: 1px solid #e4eee7; border-radius: 12px; min-height: 68px; padding: 5px; font-weight: 700; font-size: 14px; white-space: nowrap; }
.shortcut .icon-box { width: 33px; height: 33px; flex-basis: 33px; border-radius: 9px; }
.shortcut[disabled] { opacity: .5; }
</style>
