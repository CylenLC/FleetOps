<script setup lang="ts">
import FleetIcon from './FleetIcon.vue'
import { computed, onMounted, ref, watch } from 'vue'
import DateFields from './DateFields.vue'
import EmptyState from './EmptyState.vue'
import ExpenseRow from './ExpenseRow.vue'
import IncomeRow from './IncomeRow.vue'
import SearchSelect from './SearchSelect.vue'
import { expenseStates, groupByDay, labels, money, openPage, receiptStates, reimburseLabel, reimburseStates, type RecordData } from '../utils/domain'
import { usePaged } from '../utils/paging'

const props = defineProps<{
  kind: 'incomes' | 'expenses' | 'reimbursements'; owner?: boolean
  scope?: RecordData; hideSearch?: boolean
}>()
const expanded = ref(false)
const filters = ref<RecordData>({})
const names = ref<Record<string, string>>({})
const endpoint = computed(() => '/' + props.kind)
const { items, loading, error, more, load, count } = usePaged(() => endpoint.value, () => ({ ...filters.value, ...Object.fromEntries(Object.entries(props.scope || {}).filter(([, value]) => value != null && value !== '')) }))
const fields = computed<{ key: string; label: string; endpoint: string; labelKey?: string }[]>(() => {
  if (props.kind === 'reimbursements') return props.owner ? [{ key: 'driver_id', label: '司机', endpoint: '/drivers' }] : []
  const vehicle = props.owner && !props.scope?.vehicle_id ? [{ key: 'vehicle_id', label: '车辆', endpoint: '/vehicles', labelKey: 'plate' }] : []
  const driver = props.owner && !props.scope?.driver_id ? [{ key: 'driver_id', label: '司机', endpoint: '/drivers' }] : []
  if (props.kind === 'incomes') return [...vehicle, { key: 'customer_id', label: '客户', endpoint: '/customers' }]
  return [...vehicle, ...(!props.scope?.category_id ? [{ key: 'category_id', label: '费用分类', endpoint: '/categories' }] : []),
    ...driver]
})
const days = computed(() => {
  const key = props.kind === 'expenses' ? 'occurred_on' : props.kind === 'incomes' ? 'trip_date' : 'paid_on'
  return groupByDay(items.value, key)
})
const statusOptions = computed(() => props.kind === 'incomes' ? receiptStates : expenseStates)
onMounted(() => { void load() })
watch(() => [props.kind, props.scope] as const, ([kind], [previous]) => {
  if (kind !== previous) { filters.value = {}; names.value = {} }
  void load()
}, { deep: true })
function reset() {
  filters.value = {}
  names.value = {}
  void load()
}
function select(key: string, options: string[], event: any) {
  filters.value[key] = options[Number(event.detail.value) - 1] || ''
}
defineExpose({ refresh: () => load(), next: () => load(false) })
</script>
<template>
  <view class="stack ledger-list">
    <view v-if="!hideSearch" class="stack">
      <view class="between">
        <text class="small subtle">共 {{ count }} 条记录</text>
        <button role="button" class="text-link" @click="expanded = !expanded"><FleetIcon name="filter" :size="16" />{{ expanded ? '收起筛选' : '筛选' }}</button>
      </view>
      <view v-if="expanded" class="stack">
        <label v-if="kind === 'incomes'" class="field"><text class="field-label">客户或业务编号</text><input v-model="filters.q" class="field-input" placeholder="输入关键字" @confirm="load()" /></label>
        <DateFields v-if="!scope?.start && !scope?.end" v-model:start="filters.start" v-model:end="filters.end" />
        <view v-if="kind !== 'reimbursements' && !scope?.status" class="field">
          <text class="field-label">{{ kind === 'incomes' ? '收款状态' : '费用状态' }}</text>
          <picker :range="['全部', ...statusOptions.map(i => labels[i])]" :value="statusOptions.indexOf(filters.status) + 1" @change="select('status', statusOptions, $event)"><view class="field-input">{{ labels[filters.status] || '全部' }}</view></picker>
        </view>
        <view v-if="kind === 'expenses' && !scope?.reimbursement" class="field">
          <text class="field-label">报销状态</text>
          <picker :range="['全部', ...reimburseStates.map(i => labels[reimburseLabel(i)])]" :value="reimburseStates.indexOf(filters.reimbursement) + 1" @change="select('reimbursement', reimburseStates, $event)"><view class="field-input">{{ labels[reimburseLabel(filters.reimbursement)] || '全部' }}</view></picker>
        </view>
        <view v-for="field in fields" :key="field.key" class="field"><text class="field-label">{{ field.label }}</text>
          <SearchSelect v-model="filters[field.key]" :selected="names[field.key]" :endpoint="field.endpoint" :label-key="field.labelKey" :title="field.label" optional @selected="names[field.key] = $event" />
        </view>
        <view class="grid-two"><button role="button" class="btn outline" @click="reset">重置</button><button role="button" class="btn primary" @click="load()">应用筛选</button></view>
      </view>
    </view>
    <view class="journal">
      <view v-for="group in days" :key="group.day" class="journal-day">
        <view class="day-heading">{{ group.day }}</view>
        <template v-for="row in group.rows" :key="row.id">
          <ExpenseRow v-if="kind === 'expenses'" :row="row" :owner="owner" :hide-plate="Boolean(scope?.vehicle_id)" />
          <IncomeRow v-else-if="kind === 'incomes'" :row="row" :hide-plate="Boolean(scope?.vehicle_id)" />
          <button role="button" v-else class="row ledger-row" @click="openPage('common/detail', { kind: 'expenses', id: row.expense_id })">
            <FleetIcon name="reimbursement" :size="18" />
            <view class="row-main">
              <text class="strong truncate">{{ row.category_name }}<text v-if="owner && row.driver_name"> · {{ row.driver_name }}</text></text>
              <text class="subtle small">{{ row.plate }} · {{ row.method }}</text>
              <view v-if="row.reversed_on" class="small danger">已更正 · {{ row.reversal_note }}</view>
            </view>
            <text class="number ledger-amount" :class="{ subtle: row.reversed_on }">¥{{ money(row.amount_fen) }}</text>
          </button>
        </template>
      </view>
      <EmptyState :busy="loading" :error="error" :empty="!items.length" @retry="load(!items.length)" />
      <button role="button" v-if="more && !loading" class="btn compact more" @click="load(false)">加载更多</button>
    </view>
  </view>
</template>
<style scoped>.ledger-list { gap:4px; } .more { margin: 10px auto 0; }</style>
