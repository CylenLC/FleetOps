<script setup lang="ts">
import FleetIcon from './FleetIcon.vue'
import { computed, ref } from 'vue'
import { expenseIcon } from '../utils/domain'
import { usePaged } from '../utils/paging'

const props = defineProps<{
  modelValue?: number | string | null
  selected?: string
  endpoint: string
  title: string
  labelKey?: string
  filters?: Record<string, unknown>
  optional?: boolean
  disabled?: boolean
}>()
const emit = defineEmits<{ 'update:modelValue': [number | null]; selected: [string]; picked: [Record<string, any>] }>()
const show = ref(false)
const query = ref('')
const label = computed(() => props.labelKey || 'name')
const { items, loading, error, more, load } = usePaged(() => props.endpoint, () => ({ ...props.filters, q: query.value }))
function toggle() {
  if (props.disabled) return
  show.value = true
  query.value = ''
  void load()
}
function select(id: number | null, name = '', item?: Record<string, any>) {
  emit('update:modelValue', id)
  emit('selected', name)
  if (item) emit('picked', item)
  show.value = false
}
</script>
<template>
  <button role="button" class="field-input choose between" :disabled="disabled" @click="toggle">
    <text :class="{ subtle: !modelValue }">{{ selected || (modelValue ? '#' + modelValue : '请选择' + title) }}</text>
    <FleetIcon v-if="!disabled" name="chevron-down" :size="15" />
  </button>
  <view v-if="show" class="sheet-overlay" @click="show = false">
    <view class="sheet card stack" @click.stop>
      <view class="between"><text class="title">选择{{ title }}</text><button role="button" class="btn compact" @click="show = false">关闭</button></view>
      <view class="flex"><input v-model="query" :aria-label="'搜索' + title" class="field-input grow" :placeholder="'搜索' + title" confirm-type="search" @confirm="load()" /><button role="button" class="btn compact" @click="load()">搜索</button></view>
      <scroll-view scroll-y class="sheet-list" @scrolltolower="load(false)">
        <button role="button" v-if="optional" class="choice row" @click="select(null)">清除选择</button>
        <button role="button" v-for="item in items" :key="item.id" class="choice row" @click="select(item.id, item[label], item)">
          <FleetIcon v-if="endpoint === '/categories'" :name="expenseIcon(item.code)" :size="18" />
          <text class="grow">{{ item[label] }}</text><text v-if="item.driver_name" class="small subtle">{{ item.driver_name }}</text>
        </button>
        <view v-if="error" class="inline-error">{{ error }}</view>
        <view v-else-if="loading" class="empty">正在加载…</view>
        <view v-else-if="!items.length" class="empty">暂无可选记录</view>
        <button role="button" v-if="more && !loading" class="btn compact" @click="load(false)">加载更多</button>
      </scroll-view>
    </view>
  </view>
</template>
<style scoped>
.choose { text-align: left; }
.sheet-overlay { position: fixed; z-index: 30; inset: 0; background: rgba(26, 30, 32, .4); display: flex; align-items: flex-end; justify-content: center; }
.sheet { background:var(--paper); border-radius: 10px 10px 0 0; padding:16px var(--gutter); width: 100%; max-width: 720px; padding-bottom: calc(16px + env(safe-area-inset-bottom)); }
.sheet-list { height: 42vh; }
.choice { width: 100%; min-height: 44px; }
</style>
