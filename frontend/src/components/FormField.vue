<script setup lang="ts">
import FleetIcon from './FleetIcon.vue'
import { computed } from 'vue'
import { businessToday } from '../utils/domain'
import type { Field } from '../utils/forms'
import SearchSelect from './SearchSelect.vue'

const props = defineProps<{ field: Field; modelValue?: any; selected?: string; disabled?: boolean }>()
const emit = defineEmits<{ 'update:modelValue': [any]; selected: [string]; picked: [Record<string, any>] }>()
const options = computed(() => props.field.options || [])
const index = computed(() => options.value.findIndex(value => String(value.key) === String(props.modelValue)))
function update(event: any) { emit('update:modelValue', event.detail?.value ?? event.target?.value) }
function change(event: any) { emit('update:modelValue', options.value[Number(event.detail.value)]?.key) }
</script>
<template>
  <view class="field">
    <text class="field-label">{{ field.label }} <text v-if="field.required" class="danger">*</text></text>
    <SearchSelect v-if="field.type === 'lookup'" :model-value="modelValue" :selected="selected" :title="field.label"
      :endpoint="field.endpoint!" :label-key="field.labelKey" :filters="field.filters" :optional="!field.required" :disabled="disabled"
      @update:model-value="emit('update:modelValue', $event)" @selected="emit('selected', $event)" @picked="emit('picked', $event)" />
    <picker v-else-if="field.type === 'pick'" :range="options" range-key="name" :value="Math.max(index, 0)" :disabled="disabled || !options.length" @change="change">
      <view class="field-input between" :aria-label="field.label"><text :class="{ subtle: index < 0 }">{{ options[index]?.name || '请选择' + field.label }}</text><FleetIcon v-if="!disabled" name="chevron-down" :size="15" /></view>
    </picker>
    <picker v-else-if="field.type === 'date'" mode="date" :value="modelValue || businessToday()" :end="businessToday()" :disabled="disabled" @change="emit('update:modelValue', String($event.detail.value))">
      <view class="field-input between"><text :class="{ subtle: !modelValue }">{{ modelValue || '选择日期' }}</text><FleetIcon name="calendar" :size="17" /></view>
    </picker>
    <switch v-else-if="field.type === 'boolean'" :checked="!!modelValue" :disabled="disabled" color="#216b4e" @change="update" />
    <textarea v-else-if="field.type === 'note'" :value="modelValue || ''" :aria-label="field.label" class="field-input" maxlength="2000" :disabled="disabled" :placeholder="field.label" @input="update" />
    <view v-else-if="field.key === 'amount_fen'" class="amount-entry"><text>¥</text><input :aria-label="field.label" :value="modelValue ?? ''" :disabled="disabled" type="digit" placeholder="0.00" confirm-type="done" :cursor-spacing="28" @input="update" /></view>
    <input v-else :value="modelValue ?? ''" :aria-label="field.label" class="field-input" :type="field.type === 'integer' ? 'number' : field.type === 'decimal' ? 'digit' : 'text'"
      :password="field.type === 'password'" :placeholder="field.type === 'password' ? '请输入密码' : field.label" :maxlength="field.type === 'password' ? 128 : 200" :disabled="disabled" @input="update" />
  </view>
</template>

<style scoped>
.amount-entry { display:flex; align-items:center; gap:5px; border-bottom:1px solid var(--line); padding:0 0 4px; font-size:23px; font-weight:500; }
.amount-entry:focus-within { border-color:var(--mark); }
.amount-entry input { flex:1; min-width:0; height:52px; font-size:36px; font-weight:550; font-variant-numeric:tabular-nums; color:var(--ink); }
</style>
