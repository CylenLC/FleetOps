<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { api } from '../../api/http'
import AppShell from '../../components/AppShell.vue'
import Attachments from '../../components/Attachments.vue'
import EmptyState from '../../components/EmptyState.vue'
import FormField from '../../components/FormField.vue'
import { requireRole, useAuth, wechatCode } from '../../stores/auth'
import { businessToday, calculatedFuel, errorMessage, fen, money, opKey, openPage, yuanInput, type RecordData } from '../../utils/domain'
import { detailFields, forms, type Field } from '../../utils/forms'

const auth = useAuth()
const kind = ref('')
const id = ref<number>()
const correction = ref<number>()
const camera = ref(false)
const preferredCode = ref('')
const model = ref<RecordData>({})
const extensions = ref<RecordData>({})
const category = ref('')
const loadingCategory = ref(false)
const selected = ref<Record<string, string>>({})
const historyVehicles = ref<RecordData[]>([])
const linkedVehicle = ref<number | null>(null)
const source = ref<RecordData>()
const attachments = ref<string[]>([])
const uploadBusy = ref(false)
const uploadFailed = ref(false)
const error = ref('')
const loadError = ref('')
const loading = ref(true)
const busy = ref(false)
const editing = computed(() => !!id.value && ['expenses', 'vehicles', 'drivers', 'customers', 'categories'].includes(kind.value))
const expense = computed(() => kind.value === 'expenses')
const owner = computed(() => auth.user?.role === 'owner')
const attachKind = computed(() => expense.value ? 'expenses' : kind.value === 'incomes' ? 'incomes' : undefined)
const title = computed(() => {
  const label = forms[kind.value]?.name || '业务表单'
  if (kind.value === 'wechat') return auth.user?.wechat_bound ? '解绑微信' : '绑定微信'
  if (kind.value === 'expenses') return correction.value ? '更正费用' : (editing.value ? '修改费用' : '登记费用')
  if (kind.value === 'incomes') return '录入运输收入'
  return ['vehicles', 'drivers', 'customers', 'categories'].includes(kind.value) ? (editing.value ? '编辑' : '新增') + label : label
})
const fields = computed(() => {
  const base = (forms[kind.value]?.fields || []).filter(field => {
    if (editing.value && kind.value === 'drivers' && ['username', 'password'].includes(field.key)) return false
    return !(expense.value && !owner.value && field.key === 'driver_id')
  })
  if (expense.value && !owner.value) {
    return base.map(field => field.key === 'vehicle_id'
      ? { ...field, type: 'pick' as const, options: historyVehicles.value.map(row => ({ key: String(row.id), name: row.plate })) }
      : field)
  }
  return base
})
const moreFields = ref(false)
const driverExpense = computed(() => expense.value && !owner.value)
const primaryKeys = ['amount_fen', 'category_id', 'payment']
const visibleFields = computed(() => driverExpense.value
  ? primaryKeys.flatMap(key => fields.value.filter(field => field.key === key))
  : fields.value)
const extraFields = computed(() => fields.value.filter(field => !primaryKeys.includes(field.key)))
const currentPlate = computed(() => historyVehicles.value.find(row => row.id === Number(model.value.vehicle_id))?.plate)
const submitLabel = computed(() => {
  const amount = fen(model.value.amount_fen)
  return ['提交', amount ? '¥' + money(amount) : '', selected.value.category_id || '费用'].filter(Boolean).join(' ')
})
const specific = computed(() => detailFields[category.value] || [])
const fuel = computed(() => calculatedFuel(extensions.value.liters, extensions.value.price_per_liter))
const incomeTotal = computed(() => {
  const a = fen(model.value.base_fen)
  const b = model.value.extra_fen ? fen(model.value.extra_fen) : 0
  return a === null || b === null ? undefined : a + b
})
const paymentAmount = computed(() => kind.value === 'receipt' ? source.value?.outstanding_fen : source.value?.amount_fen)
const vehicleLocked = computed(() => Boolean(correction.value || (expense.value && source.value?.status === 'rejected' && !owner.value)))
const requiresOwner = computed(() => !['expenses', 'password', 'wechat'].includes(kind.value) || !!correction.value)
let lastPayload = ''
let lastKey = ''
let vehicleRequest = 0
let categoryRequest = 0
let ready = false
let writingCalculated = false
let filledByCalculation = false

onLoad(options => {
  kind.value = options?.kind || ''
  id.value = Number(options?.id) || undefined
  correction.value = Number(options?.corrects) || undefined
  preferredCode.value = options?.code || ''
  camera.value = options?.camera === '1'
  if (options?.vehicle_id) model.value.vehicle_id = Number(options.vehicle_id)
  if (options?.plate) selected.value.vehicle_id = options.plate
  void load()
})

function fill(row: RecordData) {
  for (const field of forms[kind.value].fields) {
    const value = row[field.key]
    if (value == null) continue
    model.value[field.key] = field.key.endsWith('_fen') ? yuanInput(value) : value
  }
  selected.value = { ...selected.value, ...(row.plate ? { vehicle_id: row.plate } : {}),
    ...(row.driver_name ? { driver_id: row.driver_name } : {}), ...(row.category_name ? { category_id: row.category_name } : {}) }
  extensions.value = row.details ? { ...row.details } : {}
  category.value = row.category_code || ''
}
async function availableVehicles(day: string, preferCurrent = false) {
  const sequence = ++vehicleRequest
  const result = await api('/driver/vehicles', 'GET', { day })
  if (sequence !== vehicleRequest) return
  historyVehicles.value = result.items
  linkedVehicle.value = result.current_vehicle_id
  const existing = Number(model.value.vehicle_id)
  const preferred = result.items.find((row: RecordData) => row.id === result.current_vehicle_id)
  const remainsAvailable = result.items.some((row: RecordData) => row.id === existing)
  if (!vehicleLocked.value && !remainsAvailable) {
    model.value.vehicle_id = preferred?.id || (result.items.length === 1 ? result.items[0].id : undefined)
  } else if (preferCurrent && !existing && preferred) model.value.vehicle_id = preferred.id
}
async function load() {
  if (!forms[kind.value] || !requireRole(requiresOwner.value ? 'owner' : (kind.value === 'wechat' ? 'driver' : undefined))) {
    loadError.value = '此表单不可用'
    loading.value = false
    return
  }
  loadError.value = ''
  loading.value = true
  ready = false
  try {
    const day = businessToday()
    const current = kind.value
    model.value = { vehicle_id: model.value.vehicle_id }
    if (current === 'vehicles') Object.assign(model.value, { status: 'active', initial_km: 0, current_km: 0 })
    if (['drivers', 'customers', 'categories'].includes(current)) model.value.active = true
    if (current === 'incomes') model.value.trip_date = day
    if (expense.value) Object.assign(model.value, { occurred_on: day, payment: owner.value ? 'company' : 'driver' })
    if (['receipt', 'reimburse'].includes(current)) model.value.paid_on = day
    if (current === 'reverse') model.value.reversed_on = day
    if (editing.value || correction.value) {
      const row = await api('/' + current + '/' + (id.value || correction.value))
      source.value = row
      fill(row)
      if (editing.value && expense.value) attachments.value = row.attachments.map((item: RecordData) => item.id)
    } else if (current === 'company') fill(await api('/settings/company') || {})
    else if (current === 'assignment') {
      const row = await api('/drivers/' + id.value)
      source.value = row
      if (row.vehicle) {
        model.value.vehicle_id = row.vehicle.id
        selected.value.vehicle_id = row.vehicle.plate
      }
    } else if (current === 'receipt') {
      source.value = await api('/incomes/' + id.value)
      model.value.amount_fen = yuanInput(source.value?.outstanding_fen)
    } else if (['reimburse', 'revoke'].includes(current)) source.value = await api('/expenses/' + id.value)
    if (expense.value && !owner.value) await availableVehicles(model.value.occurred_on, !editing.value)
    if (expense.value && !model.value.category_id && preferredCode.value) {
      const result = await api('/categories', 'GET', { code: preferredCode.value, active: true })
      const first = result.items[0]
      if (first) {
        model.value.category_id = first.id
        selected.value.category_id = first.name
        category.value = first.code
      }
    }
    ready = true
  } catch (e) { loadError.value = errorMessage(e) }
  finally { loading.value = false }
}
watch(() => model.value.occurred_on, day => {
  if (ready && expense.value && !owner.value && day) {
    error.value = ''
    void availableVehicles(day).catch(e => { error.value = errorMessage(e) })
  }
})
watch(() => model.value.category_id, async id => {
  if (!ready || !expense.value || !id) return
  const ticket = ++categoryRequest
  loadingCategory.value = true
  try {
    const result = await api('/categories/' + id)
    if (ticket === categoryRequest && category.value !== result.code) {
      category.value = result.code
      extensions.value = {}
    }
  } catch (e) { if (ticket === categoryRequest) error.value = errorMessage(e) }
  finally { if (ticket === categoryRequest) loadingCategory.value = false }
})
watch(fuel, value => {
  if (!ready || value === null || category.value !== 'fuel' || (model.value.amount_fen && !filledByCalculation)) return
  useSuggested(value)
})
watch(() => model.value.amount_fen, () => { if (!writingCalculated) filledByCalculation = false }, { flush: 'sync' })
function useSuggested(amount: number) {
  writingCalculated = true
  model.value.amount_fen = yuanInput(amount)
  filledByCalculation = true
  writingCalculated = false
}
function valueFor(field: Field, state: RecordData) {
  const value = state[field.key]
  const empty = value === undefined || value === null || (typeof value === 'string' && !value.trim())
  if (empty) {
    if (field.required) throw new Error('请填写' + field.label)
    return undefined
  }
  if (field.key.endsWith('_fen')) {
    const amount = fen(value)
    if (amount === null || (!['base_fen', 'extra_fen'].includes(field.key) && amount === 0)) throw new Error('请输入有效金额，最多两位小数')
    return amount
  }
  if (field.type === 'integer') {
    if (!/^\d+$/.test(String(value)) || !Number.isSafeInteger(Number(value))) throw new Error(field.label + '须为非负整数')
    return Number(value)
  }
  if (field.key.endsWith('_id')) return Number(value)
  return typeof value === 'string' && field.type !== 'password' ? value.trim() : value
}
function payloadFor(options: Field[], state: RecordData) {
  const payload: RecordData = {}
  for (const field of options) {
    const value = valueFor(field, state)
    if (value !== undefined) payload[field.key] = value
  }
  return payload
}
function keyFor(endpoint: string, payload: RecordData) {
  const fingerprint = endpoint + JSON.stringify(payload)
  if (fingerprint !== lastPayload) { lastPayload = fingerprint; lastKey = opKey() }
  return lastKey
}
async function save(submit = true) {
  if (busy.value || loading.value || loadingCategory.value || uploadBusy.value) return
  error.value = ''
  busy.value = true
  try {
    if (uploadFailed.value) throw new Error('请重试上传或移除失败的凭证')
    const current = kind.value
    if (expense.value && !owner.value && !linkedVehicle.value) throw new Error('当前没有绑定车辆，请联系老板分配')
    const payload = payloadFor(fields.value, model.value)
    const endpoint = '/' + current + (editing.value ? '/' + id.value : '')
    let newDriver: RecordData | undefined
    if (expense.value) {
      const result = { ...payload, submit, details: payloadFor(specific.value, extensions.value), attachment_ids: attachments.value,
        ...(editing.value ? { revision: source.value?.revision } : {}),
        ...((correction.value || source.value?.corrects_id) ? { corrects_id: correction.value || source.value?.corrects_id } : {}) }
      await api(endpoint, editing.value ? 'PUT' : 'POST', result, keyFor(endpoint, result))
    } else if (current === 'incomes') {
      const result = { ...payload, attachment_ids: attachments.value }
      await api(endpoint, 'POST', result, keyFor(endpoint, result))
    } else if (current === 'assignment') {
      await api('/drivers/' + id.value + '/assignment', 'PUT', { vehicle_id: payload.vehicle_id || null })
    } else if (current === 'company') await api('/settings/company', 'PUT', payload)
    else if (['password', 'reset'].includes(current)) {
      const password = payload.new_password || payload.password
      if (password !== payload.confirm) throw new Error('两次输入的密码不一致')
      if (password.length < 10) throw new Error('新密码至少 10 位')
      if (current === 'reset') await api('/drivers/' + id.value + '/reset-password', 'POST', { password })
      else {
        await api('/users/me/password', 'POST', { old_password: payload.old_password, new_password: password })
        auth.clear()
        uni.showToast({ title: '密码已修改，请重新登录', icon: 'none' })
        return
      }
    } else if (current === 'wechat') {
      if (auth.user?.wechat_bound) {
        await api('/auth/wechat/unbind', 'POST', { username: auth.user.username, password: payload.password })
        auth.clear()
        return
      }
      await api('/auth/wechat/bind', 'POST', { password: payload.password, code: await wechatCode() })
      await auth.refresh()
    } else if (['receipt', 'reimburse', 'reverse', 'revoke'].includes(current)) {
      const targets: Record<string, string> = { receipt: '/incomes/' + id.value + '/receipts', reimburse: '/expenses/' + id.value + '/reimbursements',
        reverse: '/reimbursements/' + id.value + '/reverse', revoke: '/expenses/' + id.value + '/revoke' }
      await api(targets[current], 'POST', payload, keyFor(targets[current], payload))
    } else {
      const row = await api(endpoint, editing.value ? 'PUT' : 'POST', payload)
      if (!editing.value && current === 'drivers') newDriver = row
    }
    uni.showToast({ title: expense.value ? (submit ? '费用已入账' : (source.value?.status === 'rejected' ? '修改已保存' : '草稿已保存')) : '操作成功', icon: 'success' })
    if (newDriver) {
      const driverId = newDriver.id
      uni.redirectTo({ url: '/pages/common/detail?kind=drivers&id=' + driverId })
    } else if (getCurrentPages().length > 1) uni.navigateBack()
    else if (auth.user) uni.reLaunch({ url: '/pages/' + auth.user.role + '/home' })
  } catch (e) { error.value = errorMessage(e) }
  finally { busy.value = false }
}
</script>
<template>
  <AppShell :title="title" back>
    <view class="page-content stack form-page">
      <EmptyState :busy="loading" :error="loadError" @retry="load" />
      <template v-if="!loading && !loadError">
        <view v-if="expense && !owner && !linkedVehicle" class="inline-error">当前没有绑定车辆，请联系老板分配后再登记费用。</view>
        <view v-if="kind === 'assignment'" class="card small subtle">每名司机同一时间可驾驶一辆车。更换车辆时会保留原分配历史。</view>
        <view v-if="['receipt', 'reimburse'].includes(kind)" class="card between"><text>{{ kind === 'receipt' ? '当前待收款' : '本次全额报销' }}</text><text class="number money">¥{{ money(paymentAmount) }}</text></view>
        <view v-if="['reverse', 'revoke'].includes(kind)" class="card warn">{{ kind === 'reverse' ? '请先在线下完成退款或付款更正，再在这里登记。' : '撤销后，该费用将从经营费用中扣除，原凭证及审核记录仍可查看。' }}</view>
        <view v-if="correction" class="card small subtle">更正关联原费用 {{ source?.reference }}，请核对金额及凭证。</view>
        <view v-if="camera && attachKind" class="card stack"><view class="title">费用凭证</view><Attachments v-model:ids="attachments" :kind="attachKind" editable camera-first @busy="uploadBusy = $event" @failed="uploadFailed = $event" /></view>
        <view class="card form-group">
          <template v-for="field in visibleFields" :key="field.key">
            <view v-if="driverExpense && field.key === 'payment'" class="field">
              <text class="field-label">谁付的钱</text>
              <view class="filters"><button role="button" class="filter" :class="{selected: model.payment === 'driver'}" @click="model.payment = 'driver'">我垫付</button>
              <button role="button" class="filter" :class="{selected: model.payment !== 'driver'}" @click="model.payment = 'company'">公司付</button></view>
              <FormField v-if="model.payment !== 'driver'" v-model="model.payment" :field="{ ...field, options: field.options?.filter(item => item.key !== 'driver') }" />
            </view>
            <FormField v-else v-model="model[field.key]" :field="field" :selected="selected[field.key]" :disabled="busy || (vehicleLocked && field.key === 'vehicle_id')" @selected="selected[field.key] = $event" />
            <view v-if="field.key === 'amount_fen' && expense && fuel !== null" class="between fuel-hint">
              <text>参考金额 ¥{{ money(fuel) }}<text v-if="fen(model.amount_fen) !== fuel"> · 将保存实际金额</text></text>
              <button role="button" v-if="fen(model.amount_fen) !== fuel" class="btn compact" @click="useSuggested(fuel)">采用参考金额</button>
            </view>
          </template>
          <view v-if="kind === 'incomes'" class="between rule income-total"><text>收入合计</text><text class="number money">¥{{ money(incomeTotal) }}</text></view>
          <button role="button" v-if="kind === 'assignment' && model.vehicle_id" class="btn outline" @click="model.vehicle_id = null; selected.vehicle_id = ''">解除车辆分配</button>
          <button role="button" v-if="kind === 'incomes'" class="btn compact outline" @click="openPage('common/form', { kind: 'customers' })">新增客户</button>
        </view>
        <view v-if="expense && specific.length" class="card form-group">
          <view class="title">费用详情 <text class="small subtle">选填</text></view>
          <FormField v-for="field in specific" :key="field.key" v-model="extensions[field.key]" :field="field" :disabled="busy" />
        </view>
        <view v-if="!camera && attachKind" class="card stack"><view class="title">凭证图片</view><Attachments v-model:ids="attachments" :kind="attachKind" editable @busy="uploadBusy = $event" @failed="uploadFailed = $event" /></view>
        <view v-if="driverExpense" class="stack">
          <button role="button" class="row between" @click="moreFields = !moreFields"><text>{{ currentPlate || '选择车辆' }} · {{ model.occurred_on }}</text><text class="subtle">{{ moreFields ? '收起' : '修改 / 备注' }}</text></button>
          <view v-if="moreFields || !model.vehicle_id" class="card form-group"><FormField v-for="field in extraFields" :key="field.key" v-model="model[field.key]" :field="field" :disabled="vehicleLocked && field.key === 'vehicle_id'" /></view>
        </view>
        <view v-if="error" class="inline-error">{{ error }}</view>
        <view class="stack submit-actions">
          <button role="button" v-if="expense" class="btn outline" :disabled="busy || uploadBusy || loadingCategory || (!owner && !linkedVehicle)" @click="save(false)">{{ source?.status === 'rejected' ? '暂存修改' : '保存草稿' }}</button>
          <button role="button" class="btn primary" :disabled="busy || uploadBusy || loadingCategory || (expense && !owner && !linkedVehicle)" @click="save()">{{ busy ? '正在保存…' : uploadBusy ? '凭证上传中…' : expense ? (owner ? '确认费用' : submitLabel) : title === '登记实际收款' ? '确认收款' : '确认保存' }}</button>
        </view>
      </template>
    </view>
  </AppShell>
</template>
<style scoped>
.submit-actions .primary { order:-1; }

.form-page { padding-bottom: calc(28px + env(safe-area-inset-bottom)); }
.fuel-hint { background: #eaf4ec; padding: 7px 9px; border-radius: 8px; font-size: 12px; color: #27674b; }
.income-total { padding-top: 11px; }
</style>
