<script setup lang="ts">
import DateFields from './DateFields.vue'
import { periods, type Period, type Range } from '../utils/report'
defineProps<{ period: Period; range: Range; busy?: boolean; includeAll?: boolean }>()
defineEmits<{ choose: [Period]; apply: []; 'update:range': [Range] }>()
</script>

<template>
  <view class="period-control">
    <view class="period-options">
      <button v-for="item in periods" :key="item.key" role="button" class="filter" :class="{ selected: period === item.key }" @click="$emit('choose', item.key)">{{ item.name }}</button>
    </view>
    <button v-if="includeAll" role="button" class="text-link cumulative" :class="{ selected: period === 'all' }" @click="$emit('choose', 'all')">累计</button>
    <view v-if="period === 'custom'" class="stack custom-range">
      <DateFields :start="range.start" :end="range.end"
        @update:start="$emit('update:range', { ...range, start: $event })"
        @update:end="$emit('update:range', { ...range, end: $event })" />
      <button role="button" class="btn compact primary" :disabled="busy" @click="$emit('apply')">应用日期</button>
    </view>
  </view>
</template>

<style scoped>
.period-control { border-bottom:1px solid var(--line); }
.period-options { display:flex; justify-content:space-between; gap:4px; }
.period-options .filter { min-height:44px; padding:4px; white-space:nowrap; }
.cumulative { min-height:38px; }
.cumulative.selected { color:var(--mark); }
.custom-range { padding:12px 0; }
</style>
