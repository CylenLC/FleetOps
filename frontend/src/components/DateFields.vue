<script setup lang="ts">
import { businessToday } from '../utils/domain'
defineProps<{ start?: string; end?: string }>()
defineEmits<{ 'update:start': [string]; 'update:end': [string] }>()
</script>
<template>
  <view class="grid-two">
    <view class="field"><text class="field-label">开始日期</text><picker mode="date" :value="start || businessToday()" @change="$emit('update:start', String($event.detail.value))"><view class="field-input">{{ start || '不限' }}</view></picker></view>
    <view class="field"><text class="field-label">结束日期</text><picker mode="date" :value="end || businessToday()" @change="$emit('update:end', String($event.detail.value))"><view class="field-input">{{ end || '不限' }}</view></picker></view>
  </view>
</template>
