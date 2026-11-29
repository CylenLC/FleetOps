<script setup lang="ts">
import { ref } from 'vue'
import { onPullDownRefresh, onShow } from '@dcloudio/uni-app'
import { api } from '../../api/http'
import AppShell from '../../components/AppShell.vue'
import BusinessChart from '../../components/BusinessChart.vue'
import DateFields from '../../components/DateFields.vue'
import EmptyState from '../../components/EmptyState.vue'
import SearchSelect from '../../components/SearchSelect.vue'
import { requireRole } from '../../stores/auth'
import { businessToday, errorMessage, money, openPage, type RecordData } from '../../utils/domain'

const periods = [{ key: 'today', name: '今日' }, { key: 'week', name: '本周' }, { key: 'month', name: '本月' },
  { key: 'year', name: '本年' }, { key: 'custom', name: '自定义' }]
const shortcuts = [{ kind: 'vehicles', icon: 'flag', name: '新增车辆' }, { kind: 'drivers', icon: 'personadd', name: '添加司机' },
  { kind: 'incomes', icon: 'wallet', name: '录入收入' }, { kind: 'expenses', icon: 'compose', name: '录入费用' }]
const colors = ['#237455', '#d28d42', '#67a783', '#657c99', '#b9c572', '#996d83', '#89a5a1', '#675a7a']
const period = ref('month')
const showDimensions = ref(false)
const dimensions = ref<RecordData>({})
const names = ref<Record<string, string>>({})
const dimensionOptions = [
  { id: 'vehicle_id', label: '车辆', endpoint: '/vehicles', labelKey: 'plate' },
  { id: 'driver_id', label: '司机', endpoint: '/drivers', labelKey: 'name' },
  { id: 'category_id', label: '费用分类', endpoint: '/categories', labelKey: 'name' },
]
const start = ref(businessToday().slice(0, 8) + '01')
const end = ref(businessToday())
const data = ref<RecordData>()
const busy = ref(false)
const error = ref('')
let sequence = 0
async function load() {
  if (!requireRole('owner')) return
  const current = ++sequence
  busy.value = true
  error.value = ''
  try {
    const query = period.value === 'custom' ? { period: period.value, start: start.value, end: end.value } : { period: period.value }
    const scope = Object.fromEntries(Object.entries(dimensions.value).filter(([, value]) => value != null))
    const result = await api('/stats/dashboard', 'GET', { ...query, ...scope })
    if (current === sequence) data.value = result
  } catch (e) {
    if (current === sequence) error.value = errorMessage(e)
  } finally {
    if (current === sequence) busy.value = false
    uni.stopPullDownRefresh()
  }
}
function choose(key: string) {
  period.value = key
  if (key !== 'custom') void load()
}
function navigate(path: string) {
  uni.reLaunch({ url: '/pages/owner/' + path })
}
onShow(load)
onPullDownRefresh(load)
</script>
<template>
  <AppShell title="智慧车队" subtitle="FleetOps" tab="home">
    <view class="page-content stack">
      <view class="between intro">
        <view><view class="big-title">经营总览</view><text class="subtle small">{{ data?.start || start }} 至 {{ data?.end || end }}</text></view>
        <view v-if="data" class="fleet-count"><uni-icons aria-hidden="true" type="flag" color="#317357" size="15" /><text>{{ data.running_vehicle_count }} / {{ data.vehicle_count }} 辆运营</text></view>
      </view>
      <view class="card range">
        <view class="filters"><button role="button" v-for="item in periods" :key="item.key" class="filter" :class="{ selected: period === item.key }" @click="choose(item.key)">{{ item.name }}</button></view>
        <view v-if="period === 'custom'" class="stack custom-range"><DateFields v-model:start="start" v-model:end="end" /><button role="button" class="btn compact primary" :disabled="busy" @click="load">应用日期</button></view>
        <view class="dimension-row between"><text v-if="Object.values(names).some(Boolean)" class="small subtle">{{ Object.values(names).filter(Boolean).join(' · ') }}</text><button role="button" class="btn compact outline" @click="showDimensions = !showDimensions">{{ showDimensions ? '收起筛选' : '筛选车辆、司机和费用' }}</button></view>
        <view v-if="showDimensions" class="stack custom-range">
          <view v-for="item in dimensionOptions" :key="item.id" class="field"><text class="field-label">{{ item.label }}</text>
            <SearchSelect v-model="dimensions[item.id]" :selected="names[item.id]" :endpoint="item.endpoint" :title="item.label" :label-key="item.labelKey" optional @selected="names[item.id] = $event" />
          </view>
          <view class="grid-two"><button role="button" class="btn outline compact" @click="dimensions = {}; names = {}; load()">清除筛选</button><button role="button" class="btn primary compact" @click="load()">应用筛选</button></view>
        </view>
      </view>
      <EmptyState :busy="busy && !data" :error="error" @retry="load" />
      <template v-if="data">
        <view class="hero">
          <view class="between hero-caption"><text>所选期间经营结余</text><uni-icons aria-hidden="true" type="bars" size="20" color="#a9d4bd" /></view>
          <view class="hero-money number">¥{{ money(data.balance_fen) }}</view>
          <view class="hero-breakdown">
            <view><view>运输收入</view><text class="number">¥{{ money(data.income_fen) }}</text></view>
            <view><view>经营费用</view><text class="number">¥{{ money(data.expense_fen) }}</text></view>
          </view>
        </view>
        <view class="card stack">
          <view class="title">待处理事项</view>
          <view class="todo-grid">
            <button role="button" class="todo" @click="navigate('bills?outstanding=1')"><text class="small warn">待收款</text><text class="strong truncate">¥{{ money(data.outstanding_fen) }}</text></button>
            <button role="button" class="todo" @click="navigate('approvals?tab=pending_pay')"><text class="small warn">待报销</text><text class="strong truncate">¥{{ money(data.pending_reimbursement_fen) }}</text></button>
            <button role="button" class="todo" @click="navigate('approvals')"><text class="small warn">待审核</text><text class="strong">{{ data.pending_expenses }} 笔</text></button>
          </view>
        </view>
        <view class="grid-two current-metrics">
          <view v-for="item in [['今日收入', data.today_income_fen], ['本月收入', data.month_income_fen], ['本月经营费用', data.month_expense_fen], ['本月经营结余', data.month_balance_fen]]" :key="item[0]" class="card mini-metric"><text class="subtle small">{{ item[0] }}</text><view class="number metric-value">¥{{ money(item[1]) }}</view></view>
        </view>
      </template>
      <view class="card stack">
        <view class="title">快捷操作</view>
        <view class="quick-grid">
          <button role="button" v-for="item in shortcuts" :key="item.kind" class="quick" @click="openPage('common/form', { kind: item.kind })">
            <view class="icon-box"><uni-icons aria-hidden="true" :type="item.icon" size="19" color="#28694f" /></view><text>{{ item.name }}</text>
          </button>
        </view>
      </view>
      <template v-if="data">
        <view class="card stack">
          <view class="between"><view class="title">收支趋势</view><text class="subtle tiny">单位 元</text></view>
          <BusinessChart v-if="data.trend.length" id="owner-trend" type="line" :points="data.trend" />
          <view v-else class="empty">暂无趋势数据</view>
          <view class="legend small subtle"><text><text class="dot" :style="{ background: colors[0] }" /> 运输收入</text><text><text class="dot" :style="{ background: colors[1] }" /> 经营费用</text></view>
        </view>
        <view class="card">
          <view class="title">费用构成</view>
          <view v-if="data.categories.length" class="category-layout">
            <view class="chart-panel"><BusinessChart id="owner-categories" type="ring" :points="data.categories" /></view>
            <view class="grow stack category-legend"><view v-for="(item, i) in data.categories" :key="item.id" class="between small"><text class="truncate"><text class="dot" :style="{ background: colors[Number(i) % colors.length] }" /> {{ item.name }}</text><text class="number">{{ (100 * item.amount_fen / data.expense_fen).toFixed(1) }}%</text></view></view>
          </view><view v-else class="empty">暂无已确认费用</view>
        </view>
        <view class="card">
          <view class="title">单车经营结余</view>
          <button role="button" v-for="(item, i) in data.rankings" :key="item.vehicle_id" class="row rank" @click="openPage('common/detail', { kind: 'vehicles', id: item.vehicle_id })">
            <view class="rank-index">{{ Number(i) + 1 }}</view><text class="strong grow">{{ item.plate }}</text><text class="number" :class="item.balance_fen < 0 ? 'danger' : 'accent'">¥{{ money(item.balance_fen) }}</text><uni-icons aria-hidden="true" type="right" size="14" color="#6e8578" />
          </button><view v-if="!data.rankings.length" class="empty">暂无车辆</view>
        </view>
      </template>
    </view>
  </AppShell>
</template>
<style scoped>
.intro { margin-bottom: 2px; }
.fleet-count { display: flex; align-items: center; gap: 4px; background: #e5efe8; color: #31664e; padding: 6px 8px; border-radius: 8px; font-size: 11px; white-space: nowrap; }
.range { padding: 8px; }
.range .filter { flex: 1; white-space: nowrap; }
.custom-range { margin-top: 10px; }
.dimension-row { margin-top: 6px; justify-content: flex-end; }
.hero { background: #144936; color: #fff; border-radius: 18px; padding: 17px 18px 16px; }
.hero-caption { color: #c4e3d0; font-size: 13px; }
.hero-money { font-size: 36px; line-height: 1.3; margin: 2px 0 14px; overflow-wrap: anywhere; }
.hero-breakdown { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; padding-top: 10px; border-top: 1px solid #39725a; color: #c4e3d0; font-size: 11px; }
.hero-breakdown .number { color: #fff; font-size: 16px; }
.mini-metric { padding: 10px 13px; border-radius: 12px; }
.metric-value { font-size: 17px; margin-top: 1px; overflow-wrap: anywhere; }
.todo-grid { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: 6px; }
.todo { width: 100%; text-align: left; padding: 8px; border-radius: 9px; background: #fbf3e6; }
.todo .strong { display: block; font-size: 12px; }
.quick-grid { display: grid; grid-template-columns: repeat(4,1fr); }
.quick { display: flex; flex-direction: column; align-items: center; gap: 6px; font-size: 12px; font-weight: 650; }
.category-layout { display: flex; align-items: center; gap: 11px; }
.chart-panel { width: 45%; }
.category-legend { gap: 5px; }
.rank { width: 100%; }
.rank-index { width: 25px; height: 25px; border-radius: 7px; background: #e9f3eb; color: #31694e; display: flex; justify-content: center; align-items: center; font-size: 11px; }
</style>
