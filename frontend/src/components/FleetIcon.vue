<script setup lang="ts">
withDefaults(defineProps<{ name: string; size?: number; accent?: boolean; inverse?: boolean }>(), { size: 20 })
</script>

<template>
  <image
    class="fleet-icon" aria-hidden="true" mode="aspectFit"
    :src="'/static/icons/' + name + (inverse ? '-inverse' : accent ? '-accent' : '') + '.svg'"
    :style="{ width: size + 'px', height: size + 'px' }"
  />
</template>

<style scoped>
.fleet-icon { display: block; flex-shrink: 0; }
</style>
