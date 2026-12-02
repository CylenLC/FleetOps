<script setup lang="ts">
import { computed } from 'vue'
import { labels } from '../utils/domain'

const props = defineProps<{
  plate?: string
  brand?: string
  model?: string
  status?: string
  context?: string
  driver?: string
  compact?: boolean
}>()
const description = computed(() => [[props.brand, props.model].filter(Boolean).join(' '), props.driver].filter(Boolean).join(' · '))
</script>

<template>
  <view class="vehicle-identity" :class="{ compact }">
    <text v-if="context" class="vehicle-context">{{ context }}</text>
    <view class="between vehicle-heading">
      <text class="plate vehicle-plate">{{ plate || '未分配车辆' }}</text>
      <view v-if="status" class="vehicle-status" :class="status">
        <text class="status-dot" /><text>{{ labels[status] }}</text>
      </view>
    </view>
    <text v-if="description" class="small subtle vehicle-description">{{ description }}</text>
  </view>
</template>

<style scoped>
.vehicle-identity { min-width: 0; }
.vehicle-context,.vehicle-description { display: block; color: var(--muted); }
.vehicle-context { font-size: 13px; }
.vehicle-heading { align-items: baseline; gap: 8px; }
.vehicle-context + .vehicle-heading { margin-top: 3px; }
.vehicle-plate { font-size: 30px; line-height: 1.22; overflow-wrap: anywhere; }
.vehicle-status { display: flex; align-items: center; gap: 5px; flex: none; font-size: 12px; color: var(--muted); }
.status-dot { width: 5px; height: 5px; border-radius: 50%; background: currentColor; }
.vehicle-status.active .status-dot { color: var(--positive); }
.vehicle-status.repair { color: var(--waiting); }
.vehicle-description { margin-top: 5px; overflow-wrap: anywhere; }
.compact .vehicle-plate { font-size: 20px; }
</style>
