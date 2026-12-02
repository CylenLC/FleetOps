<script setup lang="ts">
import VehicleIdentity from '../../components/VehicleIdentity.vue'
import FleetIcon from '../../components/FleetIcon.vue'
import { computed, nextTick, ref } from 'vue'
import { onLoad, onPullDownRefresh, onReachBottom, onShow } from '@dcloudio/uni-app'
import { api } from '../../api/http'
import AppShell from '../../components/AppShell.vue'
import Attachments from '../../components/Attachments.vue'
import ExpenseComposition from '../../components/ExpenseComposition.vue'
import OperatingSummary from '../../components/OperatingSummary.vue'
import ReportPeriods from '../../components/ReportPeriods.vue'
import ReportTrend from '../../components/ReportTrend.vue'
import EmptyState from '../../components/EmptyState.vue'
import FieldList from '../../components/FieldList.vue'
import LedgerList from '../../components/LedgerList.vue'
import StatusPill from '../../components/StatusPill.vue'
import { requireRole, useAuth } from '../../stores/auth'
import { errorMessage, expenseIcon, labels, localTime, money, openPage, reimburseLabel, type RecordData } from '../../utils/domain'
import { detailFields } from '../../utils/forms'
import { usePaged } from '../../utils/paging'
import { openLedger, useReport } from '../../utils/report'

const auth = useAuth()
const kind = ref('')
const id = ref(0)
const row = ref<RecordData>()
const showHistory = ref(false)
const showDetails = ref(false)
const showCorrections = ref(false)
const vehicleDimensions = ref<RecordData>({})
const vehicleScopeNames = ref<RecordData>({})
const vehicleScopeLabel = computed(() => Object.values(vehicleScopeNames.value).filter(Boolean).join(' · '))
const { data: metrics, busy: metricsBusy, error: metricsError, period, range, init: initReport,
  load: loadMetrics, choose, apply } = useReport(() => ({ vehicle_id: id.value, ...vehicleDimensions.value }))
const busy = ref(false)
const error = ref('')
const vehicleTab = ref('all')
const bookedOnly = ref(true)
const ledger = ref<InstanceType<typeof LedgerList>>()
const owner = computed(() => auth.user?.role === 'owner')
const endpoint = computed(() => '/' + kind.value + '/' + id.value)
const title = computed(() => ({ vehicles: '车辆详情', drivers: '司机档案', incomes: '运输收入详情', expenses: '费用详情' }[kind.value] || '详情'))
const attachmentIds = computed(() => row.value?.attachments?.map((item: RecordData) => String(item.id)) || [])
const ledgerKind = computed(() => vehicleTab.value === 'income' ? 'incomes' : 'expenses')
const reportScope = computed(() => ({ ...vehicleDimensions.value, vehicle_id: id.value,
  vehicleName: row.value?.plate, ...vehicleScopeNames.value }))
const ledgerScope = computed(() => ({
  vehicle_id: id.value, driver_id: vehicleDimensions.value.driver_id,
  start: metrics.value?.start, end: metrics.value?.end,
  ...(ledgerKind.value === 'expenses' ? { status:bookedOnly.value ? 'approved' : undefined, category_id:vehicleDimensions.value.category_id } : {}),
}))
const history = usePaged(() => endpoint.value + '/assignments', () => ({}))
const { items: assignments, loading: historyLoading, error: historyError, more: historyMore } = history
const vehicleSections = [{ id: 'all', name: '费用明细' }, { id: 'income', name: '收入明细' }, { id: 'assignments', name: '司机历史' }]
const vehicleCategories = [{ id: 'all', name: '全部' }, { id: 'fuel', name: '加油' }, { id: 'repair', name: '维修' }, { id: 'maintenance', name: '保养' }, { id: 'other', name: '其他' }]
const vehicleSection = computed(() => ['income', 'assignments'].includes(vehicleTab.value) ? vehicleTab.value : 'all')
const typeScope = ref<RecordData>({})
const combinedScope = computed(() => ({ ...ledgerScope.value, ...typeScope.value }))

function form(action: string, target = id.value) { openPage('common/form', { kind: action, id: target }) }
onLoad(options => {
  kind.value = options?.kind || ''
  id.value = Number(options?.id) || 0
  if (kind.value !== 'vehicles') return
  for (const key of ['driver_id', 'category_id']) {
    const value = Number(options?.[key])
    if (value > 0) vehicleDimensions.value[key] = value
  }
  vehicleScopeNames.value = { driverName: options?.driverName, categoryName: options?.categoryName }
  initReport(options)
})
async function reload() {
  if (!id.value || !title.value || !requireRole(kind.value === 'expenses' ? undefined : 'owner')) return
  error.value = ''
  busy.value = true
  try {
    row.value = await api(endpoint.value)
    await nextTick()
    await Promise.all([kind.value === 'vehicles' ? loadMetrics() : undefined, kind.value === 'drivers' || vehicleTab.value === 'assignments' ? history.load() : ledger.value?.refresh()])
  } catch (e) { error.value = errorMessage(e) }
  finally { busy.value = false; uni.stopPullDownRefresh() }
}
onShow(reload)
onPullDownRefresh(reload)
onReachBottom(() => vehicleTab.value === 'assignments' || kind.value === 'drivers' ? history.load(false) : ledger.value?.next())
async function section(code: string) {
  error.value = ''
  try {
    const nextScope: RecordData = {}
    if (['fuel', 'repair', 'maintenance'].includes(code)) {
      const result = await api('/categories', 'GET', { code })
      if (result.items[0]) nextScope.category_id = result.items[0].id
    }
    if (code === 'other') nextScope.category_group = 'other'
    typeScope.value = nextScope
    vehicleTab.value = code
    await nextTick()
    if (code === 'assignments') await history.load()
    else await ledger.value?.refresh()
  } catch (e) { error.value = errorMessage(e) }
}
const detail = computed(() => {
  const x = row.value
  if (!x) return []
  const entries: [string, any][] = kind.value === 'vehicles'
    ? [['品牌', x.brand], ['车型', x.model], ['车辆类型', x.kind], ['载重', x.capacity_kg ? x.capacity_kg + ' 公斤' : null],
      ['购买日期', x.purchased_on], ['初始里程', x.initial_km + ' 公里'], ['当前里程', x.current_km + ' 公里'], ['当前司机', x.driver_name], ['备注', x.note]]
    : kind.value === 'drivers'
      ? [['联系电话', x.phone], ['登录账号', x.username], ['入职日期', x.hired_on], ['当前车辆', x.vehicle?.plate], ['备注', x.note]]
      : kind.value === 'incomes'
        ? [['业务编号', x.reference], ['车辆', x.plate], ['司机', x.driver_name], ['客户', x.customer_name],
          ['运输日期', x.trip_date], ['起点', x.origin], ['终点', x.destination], ['基础运费', '¥' + money(x.base_fen)],
          ['附加收入', '¥' + money(x.extra_fen)], ['备注', x.note]]
        : [['费用编号', x.reference], ['车辆', x.plate], ['司机', x.driver_name], ['发生日期', x.occurred_on],
          ['支付方式', labels[x.payment]], ['备注', x.note], ['创建时间', localTime(x.created_at)], ['更新时间', localTime(x.updated_at)],
          ...(x.corrects_id ? [['原费用记录', '#' + x.corrects_id] as [string, any]] : []),
          ...(detailFields[x.category_code] || []).filter(field => x.details?.[field.key] !== undefined)
            .map(field => [field.label, x.details[field.key]] as [string, any])]
  return entries.map(([label, value]) => ({ label, value: value === '' ? null : value }))
})
</script>
<template>
  <AppShell :title="title" back>
    <view class="page-content stack">
      <EmptyState :busy="busy && !row" :error="error" @retry="reload" />
      <template v-if="row">
        <view class="document-head stack">
          <VehicleIdentity v-if="kind === 'vehicles'" :plate="row.plate" :brand="row.brand" :model="row.model" :status="row.status" :driver="'当前司机 · ' + (row.driver_name || '未分配')" />
          <view v-else class="between">
            <view class="flex grow"><FleetIcon v-if="kind === 'expenses'" :name="expenseIcon(row.category_code)" :size="23" /><view class="big-title">{{ row.name || row.category_name || row.customer_name }}</view></view>
            <StatusPill v-if="row.status" :value="row.status" /><StatusPill v-if="row.receipt_status" :value="row.receipt_status" />
            <text v-if="kind === 'drivers'" class="pill" :class="row.active ? 'good' : 'wait'">{{ row.active ? '已启用' : '已停用' }}</text>
          </view>
          <view v-if="kind === 'expenses'" class="between"><view class="number money-total amount">¥{{ money(row.amount_fen) }}</view><StatusPill :value="reimburseLabel(row.reimbursement_status)" /></view>
          <view v-if="kind === 'incomes'" class="number money-total amount">¥{{ money(row.total_fen) }}</view>
          <template v-if="kind === 'expenses'">
            <view class="receipt-context"><text>{{ row.plate }} · {{ row.driver_name || '公司' }}</text><text>{{ row.occurred_on }} · {{ labels[row.payment] }}</text><text v-if="row.note">{{ row.note }}</text></view>
            <text v-if="row.status === 'rejected'" class="danger">{{ [...row.approvals].reverse().find(item => item.action === 'reject')?.note }}</text>
          </template>
          <template v-if="kind === 'vehicles' || kind === 'expenses'">
            <button role="button" class="disclosure" @click="showDetails = !showDetails">{{ kind === 'vehicles' ? '车辆档案' : '单据明细' }} {{ showDetails ? '−' : '＋' }}</button>
            <FieldList v-if="showDetails" :entries="detail" />
          </template>
          <FieldList v-else :entries="detail" />
          <view v-if="kind === 'vehicles'" class="grid-two"><button role="button" class="btn outline" @click="form('vehicles')">编辑车辆</button><button role="button" class="btn" @click="openPage('common/form', { kind: 'expenses', vehicle_id: row.id, plate: row.plate })">登记车辆费用</button></view>
          <view v-if="kind === 'drivers'" class="stack">
            <view class="grid-two"><button role="button" class="btn outline" @click="form('drivers')">编辑司机</button><button role="button" class="btn primary" :disabled="!row.active" @click="form('assignment')">分配车辆</button></view>
            <button role="button" class="btn" @click="form('reset')">重置司机密码</button>
          </view>
        </view>
        <template v-if="kind === 'vehicles'">
          <view class="card stack">
            <view class="title">单车经营</view>
            <ReportPeriods :period="period" v-model:range="range" :busy="metricsBusy" include-all @choose="choose" @apply="apply" />
            <text v-if="vehicleScopeLabel" class="small subtle">筛选范围 · {{ vehicleScopeLabel }}<text v-if="vehicleDimensions.category_id"> · 分类仅筛选支出</text></text>
            <EmptyState :busy="metricsBusy" :error="metricsError" @retry="apply" />
            <template v-if="metrics && !metricsBusy">
              <OperatingSummary :report="metrics" proportion />
              <view class="receivables">
                <button role="button" class="row between" @click="openLedger('incomes', metrics, reportScope, { outstanding:'1' })"><text>待收运费</text><text class="number">¥{{ money(metrics.outstanding_fen) }} ›</text></button>
                <button role="button" class="row between" @click="openLedger('expenses', metrics, reportScope, { reimbursement:'pending' })"><text>待报销费用</text><text class="number">¥{{ money(metrics.pending_reimbursement_fen) }} ›</text></button>
              </view>
              <text class="small subtle">按所选业务日期计算的当前未结金额</text>
            </template>
          </view>
          <template v-if="metrics && !metricsBusy">
            <ReportTrend class="card" id="vehicle-trend" :report="metrics" :scope="reportScope" />
            <ExpenseComposition class="card" :report="metrics" :scope="reportScope" />
          </template>
          <view class="filters"><button role="button" v-for="item in vehicleSections" :key="item.id" class="filter" :class="{ selected: vehicleSection === item.id }" @click="section(item.id)">{{ item.name }}</button></view>
          <view v-if="vehicleSection === 'all' && !vehicleDimensions.category_id" class="filters vehicle-categories">
            <button role="button" v-for="item in vehicleCategories" :key="item.id" class="filter" :class="{ selected: vehicleTab === item.id }" @click="section(item.id)">{{ item.name }}</button>
          </view>
          <button v-if="vehicleSection === 'all'" role="button" class="text-link" @click="bookedOnly = !bookedOnly">
            {{ bookedOnly ? '仅已入账 · 查看全部状态' : '全部状态 · 仅看已入账' }}
          </button>
          <LedgerList v-if="metrics && !metricsBusy && vehicleTab !== 'assignments'" ref="ledger" :kind="ledgerKind" :scope="combinedScope" owner />
        </template>
        <view v-if="kind === 'drivers' || (kind === 'vehicles' && vehicleTab === 'assignments')" class="card">
          <view class="title">{{ kind === 'drivers' ? '历史车辆' : '历史司机' }}</view>
          <view v-for="item in assignments" :key="item.id" class="row between"><text class="strong">{{ item.driver_name || item.plate }}</text><text class="small subtle">{{ item.started_on }} 至 {{ item.ended_on || '今' }}</text></view>
          <EmptyState :busy="historyLoading" :error="historyError" :empty="!assignments.length" @retry="history.load()" />
          <button role="button" v-if="historyMore && !historyLoading" class="btn compact" @click="history.load(false)">加载更多</button>
        </view>
        <template v-if="kind === 'expenses' || kind === 'incomes'">
          <view class="card stack"><view class="title">原始凭证 <text class="small subtle">{{ attachmentIds.length }} 张</text></view><Attachments :ids="attachmentIds" :key="kind + row.id + attachmentIds.join(',')" /></view>
        </template>
        <template v-if="kind === 'incomes'">
          <view class="card stack">
            <view class="between"><view class="title">实际收款</view><button role="button" v-if="row.outstanding_fen > 0" class="btn primary compact" @click="form('receipt')">登记收款</button></view>
            <view class="grid-two"><view><text class="small subtle">已收款</text><view class="number money">¥{{ money(row.received_fen) }}</view></view><view><text class="small warn">待收款</text><view class="number money">¥{{ money(row.outstanding_fen) }}</view></view></view>
            <view v-for="receipt in row.receipts" :key="receipt.id" class="row between">
              <view><view class="strong">{{ receipt.method }} · {{ receipt.reference }}</view><text class="small subtle">{{ receipt.paid_on }}<text v-if="receipt.note"> · {{ receipt.note }}</text></text></view><text class="number">¥{{ money(receipt.amount_fen) }}</text>
            </view>
            <view v-if="!row.receipts.length" class="empty">暂无收款</view>
          </view>
        </template>
        <template v-if="kind === 'expenses'">
          <view v-if="['draft', 'rejected'].includes(row.status) && row.created_by === auth.user?.id" class="card"><button role="button" class="btn primary" @click="form('expenses')">{{ row.status === 'rejected' ? '修改并重新提交' : '编辑草稿' }}</button></view>

          <view v-if="owner && row.status === 'approved'" class="card stack">
            <button role="button" v-if="row.reimbursement_status === 'pending'" class="btn primary" @click="form('reimburse')">确认报销 ¥{{ money(row.amount_fen) }}</button>
            <button role="button" class="disclosure" @click="showCorrections = !showCorrections">更正记录 {{ showCorrections ? '−' : '＋' }}</button>
            <template v-if="showCorrections">
            <button role="button" v-if="row.reimbursement" class="btn outline" @click="form('reverse', row.reimbursement.id)">更正报销付款</button>
            <button role="button" v-else class="btn red" @click="form('revoke')">撤销费用</button>
            </template>
          </view>
          <view v-if="owner && row.status === 'revoked'" class="card">
            <button v-if="row.corrected_by_id" role="button" class="btn outline" @click="openPage('common/detail', { kind: 'expenses', id: row.corrected_by_id })">查看关联更正</button>
            <button v-else role="button" class="btn primary" @click="openPage('common/form', { kind: 'expenses', corrects: row.id })">创建更正费用</button>
          </view>
          <view v-if="row.reimbursement" class="card"><view class="title">报销记录</view><FieldList :entries="[{ label: '已报销', value: '¥' + money(row.reimbursement.amount_fen) },
            { label: '付款日期', value: row.reimbursement.paid_on }, { label: '报销方式', value: row.reimbursement.method }, { label: '备注', value: row.reimbursement.note || '—' }]" /></view>
          <view class="card">
            <button role="button" class="disclosure" @click="showHistory = !showHistory">处理历史 · {{ row.approvals.length }} 条 {{ showHistory ? '−' : '＋' }}</button>
            <template v-if="showHistory">
            <view v-for="entry in [...row.approvals].reverse()" :key="entry.id" class="row">
              <view class="grow"><view class="between"><StatusPill :value="entry.action" /><text class="small subtle">{{ entry.operator_name }} · {{ localTime(entry.created_at) }}</text></view><text v-if="entry.note" class="small">{{ entry.note }}</text></view>
            </view>
            <view v-if="!row.approvals.length" class="empty">暂无操作记录</view>
            </template>
          </view>
        </template>
      </template>
    </view>
  </AppShell>
</template>
<style scoped>
.document-head { padding:3px 0 0; gap:10px; }
.vehicle-categories { margin-top:-12px; border-bottom:1px solid var(--line); }
.vehicle-categories .filter { min-height:44px; padding-inline:5px; font-size:13px; }
.amount { font-size:clamp(26px,8vw,38px); overflow-wrap:anywhere; }
.receipt-context { display:flex; flex-direction:column; gap:4px; color:var(--muted); font-size:14px; }
.disclosure { min-height:42px; text-align:left; color:var(--muted); font-size:14px; width:100%; }
.receivables button { width:100%; min-height:46px; }
</style>
