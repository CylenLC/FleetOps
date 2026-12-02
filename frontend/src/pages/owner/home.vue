<script setup lang="ts">
import { ref } from 'vue'
import { onShow, onPullDownRefresh } from '@dcloudio/uni-app'
import AppShell from '../../components/AppShell.vue'
import EmptyState from '../../components/EmptyState.vue'
import { api } from '../../api/http'
import { requireRole } from '../../stores/auth'
import { businessToday, errorMessage, money, openPage, type RecordData } from '../../utils/domain'
const today = businessToday()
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
        <view class="between work-heading"><text class="folio-title">待处理</text><text class="small subtle">{{ today }}</text></view>
        <view class="queue">
          <button role="button" class="row queue-item" @click="openPage('owner/approvals')"><text class="grow">司机待报销</text><text class="number">¥{{ money(data.pending_reimbursement_fen) }}</text><text class="arrow">›</text></button>
          <button role="button" class="row queue-item" @click="openPage('owner/bills', { outstanding: '1' })"><text class="grow">运输待收款</text><text class="number">¥{{ money(data.outstanding_fen) }}</text><text class="arrow">›</text></button>
        </view>
        <view class="statement">
          <view class="between"><text class="title">本月收支</text><button role="button" class="report-link" @click="openPage('owner/analysis')">经营分析 ›</button></view>
          <view class="statement-total"><text class="subtle">经营结余</text><view class="number money-total balance" :class="{ danger:data.month_balance_fen < 0 }">¥{{ money(data.month_balance_fen) }}</view></view>
          <view class="between row"><text>运输收入</text><text class="number">¥{{ money(data.month_income_fen) }}</text></view>
          <view class="between row"><text>经营费用</text><text class="number">¥{{ money(data.month_expense_fen) }}</text></view>
        </view>
        <view class="grid-two"><button role="button" class="btn primary" @click="openPage('common/form', { kind: 'incomes' })">录入收入</button><button role="button" class="btn outline" @click="openPage('common/form', { kind: 'expenses' })">录入费用</button></view>
      </template>
    </view>
  </AppShell>
</template>
<style scoped>
.work-heading { padding-top:8px; }
.queue { border-top:1px solid var(--line); border-bottom:1px solid var(--line); }
.queue-item { width:100%; font-size:16px; min-height:62px; }
.queue-item .number { font-size:19px; } .arrow,.report-link { color:var(--mark); }
.statement { background:#f1efe7; padding:14px 18px 6px; margin-top:10px; border-top:1px solid var(--line); }
.report-link { min-height:44px; font-size:13px; }
.statement-total { padding:14px 0 20px; border-bottom:1px solid #c5c6bd; }
.balance { font-size:clamp(26px,7.2vw,40px); overflow-wrap:anywhere; }
.statement .row { min-height:43px; padding:8px 0; }
</style>
