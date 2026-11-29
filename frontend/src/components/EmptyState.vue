<script setup lang="ts">
defineProps<{ busy?: boolean; error?: string; empty?: boolean; message?: string }>()
defineEmits<{ retry: [] }>()
</script>
<template>
  <view v-if="error" class="inline-error between"><text>{{ error }}</text><button role="button" class="btn compact red" @click="$emit('retry')">重试</button></view>
  <view v-else-if="busy" class="empty">正在加载…</view>
  <view v-else-if="empty" class="empty">{{ message || '暂无符合条件的记录' }}</view>
</template>
