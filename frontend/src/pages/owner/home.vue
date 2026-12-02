<script setup lang="ts">
import { onPullDownRefresh, onShow } from '@dcloudio/uni-app'
import AppShell from '../../components/AppShell.vue'
import EmptyState from '../../components/EmptyState.vue'
import OperatingSummary from '../../components/OperatingSummary.vue'
import ReportPeriods from '../../components/ReportPeriods.vue'
import ReportTrend from '../../components/ReportTrend.vue'
import { requireRole } from '../../stores/auth'
import { money, openPage } from '../../utils/domain'
import { useReport } from '../../utils/report'

const { data, busy, error, period, range, context, load, choose, apply } = useReport(() => ({ view:'overview' }))
async function refresh() {
  if (requireRole('owner')) await load()
  uni.stopPullDownRefresh()
}
onShow(refresh)
onPullDownRefresh(refresh)
</script>

<template>
  <AppShell title="车队账本" tab="home">
    <view class="page-content stack home-report">
      <view class="between"><text class="folio-title">车队经营</text><button role="button" class="text-link report-link" @click="openPage('owner/analysis', context)">经营分析 ›</button></view>
      <ReportPeriods :period="period" v-model:range="range" :busy="busy" @choose="choose" @apply="apply" />
      <EmptyState :busy="busy" :error="error" @retry="apply" />
      <template v-if="data && !busy">
        <OperatingSummary class="statement" :report="data" proportion compact />
        <view v-if="data.backlog" class="queue">
          <view class="between"><text class="title">待处理</text><text class="small subtle">全部日期</text></view>
          <button role="button" class="row queue-item" @click="openPage('owner/approvals')"><text class="grow">司机待报销</text><text class="number">¥{{ money(data.backlog.pending_reimbursement_fen) }}</text><text class="arrow">›</text></button>
          <button role="button" class="row queue-item" @click="openPage('owner/bills', { outstanding: '1' })"><text class="grow">运输待收款</text><text class="number">¥{{ money(data.backlog.outstanding_fen) }}</text><text class="arrow">›</text></button>
        </view>
        <view class="grid-two"><button role="button" class="btn primary" @click="openPage('common/form', { kind: 'incomes' })">录入收入</button><button role="button" class="btn outline" @click="openPage('common/form', { kind: 'expenses' })">录入费用</button></view>
        <ReportTrend class="card" id="fleet-preview" :report="data" compact />
      </template>
    </view>
  </AppShell>
</template>

<style scoped>
.home-report { gap:11px; }
.report-link,.arrow { color:var(--mark); }
.statement { background:var(--wash); padding:13px 14px; }
.queue { border-bottom:1px solid var(--line); padding-top:5px; }
.queue-item { width:100%; min-height:47px; }
.queue-item .number { font-size:16px; }
</style>
