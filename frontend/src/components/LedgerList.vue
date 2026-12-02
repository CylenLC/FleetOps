<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import DateFields from './DateFields.vue'
import EmptyState from './EmptyState.vue'
import ExpenseRow from './ExpenseRow.vue'
import IncomeRow from './IncomeRow.vue'
import SearchSelect from './SearchSelect.vue'
import { expenseStates, labels, money, openPage, receiptStates, reimburseLabel, reimburseStates, type RecordData } from '../utils/domain'
import { usePaged } from '../utils/paging'

const props = defineProps<{
  kind: 'incomes' | 'expenses' | 'reimbursements'; owner?: boolean
  scope?: RecordData; hideSearch?: boolean
}>()
const expanded = ref(false)
const filters = ref<RecordData>({})
const names = ref<Record<string, string>>({})
const endpoint = computed(() => '/' + props.kind)
const { items, loading, error, more, load, count } = usePaged(() => endpoint.value, () => ({ ...filters.value, ...props.scope }))
const fields = computed<{ key: string; label: string; endpoint: string; labelKey?: string }[]>(() => {
  if (props.kind === 'reimbursements') return props.owner ? [{ key: 'driver_id', label: '司机', endpoint: '/drivers' }] : []
  const vehicle = props.owner && !props.scope?.vehicle_id ? [{ key: 'vehicle_id', label: '车辆', endpoint: '/vehicles', labelKey: 'plate' }] : []
  if (props.kind === 'incomes') return [...vehicle, { key: 'customer_id', label: '客户', endpoint: '/customers' }]
  return [...vehicle, { key: 'category_id', label: '费用分类', endpoint: '/categories' },
    ...(props.owner && !props.scope?.driver_id ? [{ key: 'driver_id', label: '司机', endpoint: '/drivers' }] : [])]
})
const days = computed(() => {
  const key = props.kind === 'expenses' ? 'occurred_on' : props.kind === 'incomes' ? 'trip_date' : 'paid_on'
  const groups = new Map<string, RecordData[]>()
  for (const row of items.value) {
    const day = row[key]
    if (!groups.has(day)) groups.set(day, [])
    groups.get(day)!.push(row)
  }
  return Array.from(groups, ([day, rows]) => ({ day, rows }))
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
  <view class="stack">
    <view v-if="!hideSearch" class="stack">
      <view class="between">
        <text class="small subtle">共 {{ count }} 条记录</text>
        <button role="button" class="btn compact" @click="expanded = !expanded"><uni-icons aria-hidden="true" type="tune" size="14" color="#28694f" />{{ expanded ? '收起筛选' : '筛选' }}</button>
      </view>
      <view v-if="expanded" class="stack">
        <label v-if="kind === 'incomes'" class="field"><text class="field-label">客户或业务编号</text><input v-model="filters.q" class="field-input" placeholder="输入关键字" @confirm="load()" /></label>
        <DateFields v-model:start="filters.start" v-model:end="filters.end" />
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
        <ExpenseRow v-if="kind === 'expenses'" :row="row" :owner="owner" />
        <IncomeRow v-else-if="kind === 'incomes'" :row="row" />
        <button role="button" v-else class="row payment-row" @click="openPage('common/detail', { kind: 'expenses', id: row.expense_id })">

          <view class="row-main"><text class="strong truncate">{{ row.category_name }}<text v-if="owner && row.driver_name"> · {{ row.driver_name }}</text></text><text class="subtle small">{{ row.plate }} · {{ row.method }}</text><view v-if="row.reversed_on" class="small danger">已更正 · {{ row.reversal_note }}</view></view>
          <text class="number" :class="row.reversed_on ? 'subtle' : 'accent'">¥{{ money(row.amount_fen) }}</text>
        </button>
      </template>
      </view>
      <EmptyState :busy="loading" :error="error" :empty="!items.length" @retry="load(!items.length)" />
      <button role="button" v-if="more && !loading" class="btn compact more" @click="load(false)">加载更多</button>
    </view>
  </view>
</template>
<style scoped>.day-heading { font:600 13px var(--digits); color:var(--muted); padding:10px 8px; border-top:1px solid var(--line); background:var(--wash); } .journal-day + .journal-day { margin-top:8px; } .payment-row { width: 100%; } .more { margin: 10px auto 0; }</style>
