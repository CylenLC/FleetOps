<script setup lang="ts">
import { ref } from 'vue'
import { onShow, onPullDownRefresh } from '@dcloudio/uni-app'
import AppShell from '../../components/AppShell.vue'
import EmptyState from '../../components/EmptyState.vue'
import { api } from '../../api/http'
import { requireRole } from '../../stores/auth'
import { errorMessage, money, openPage, type RecordData } from '../../utils/domain'
const data = ref<RecordData>()
const busy = ref(false)
const error = ref('')
async function load() {
  if (!requireRole('owner')) return
  busy.value = true
  error.value = ''
  try { data.value = await api('/stats/dashboard', 'GET', { period: 'all' }) }
  catch (e) { error.value = errorMessage(e) }
  finally { busy.value = false; uni.stopPullDownRefresh() }
}
onShow(load)
onPullDownRefresh(load)
</script>
<template>
  <AppShell title="车队账本" tab="home">
    <view class="page-content stack">
      <EmptyState :busy="busy && !data" :error="error" @retry="load" />
      <template v-if="data">
        <view class="title">待处理</view>
        <view class="card">
          <button role="button" class="row between line" @click="openPage('owner/approvals')"><text>司机待报销</text><text class="number">¥{{ money(data.pending_reimbursement_fen) }} ›</text></button>
          <button role="button" class="row between line" @click="openPage('owner/bills', { outstanding: '1' })"><text>运输待收款</text><text class="number">¥{{ money(data.outstanding_fen) }} ›</text></button>
        </view>
        <view class="between"><text class="title">本月收支</text><button role="button" class="btn compact" @click="openPage('owner/analysis')">经营分析 ›</button></view>
        <view class="card">
          <view class="subtle">经营结余</view><view class="balance number">¥{{ money(data.month_balance_fen) }}</view>
          <view class="between row"><text>运输收入</text><text class="number">¥{{ money(data.month_income_fen) }}</text></view>
          <view class="between row"><text>经营费用</text><text class="number">¥{{ money(data.month_expense_fen) }}</text></view>
        </view>
        <view class="grid-two"><button role="button" class="btn primary" @click="openPage('common/form', { kind: 'incomes' })">录入收入</button><button role="button" class="btn outline" @click="openPage('common/form', { kind: 'expenses' })">录入费用</button></view>
      </template>
    </view>
  </AppShell>
</template>
<style scoped>
.line { width:100%; min-height:52px; }
.balance { font-size:32px; margin:4px 0 14px; }
</style>
