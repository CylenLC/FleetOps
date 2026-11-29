<script setup lang="ts">
defineProps<{ entries: { label: string; value: string | number | null | undefined }[] }>()
</script>
<template>
  <view class="fields-list">
    <view v-for="entry in entries" :key="entry.label" class="between field-row"><text class="subtle">{{ entry.label }}</text><text class="right">{{ entry.value ?? '—' }}</text></view>
  </view>
</template>
<style scoped>
.field-row { padding: 7px 0; align-items: flex-start; white-space: pre-wrap; overflow-wrap: anywhere; }
.field-row .subtle { flex-shrink: 0; }
.field-row + .field-row { border-top: 1px solid #eff3ef; }
</style>
