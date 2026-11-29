<script setup lang="ts">
import { labels, tones } from '../utils/domain'
defineProps<{ value: string }>()
</script>
<template><text class="pill" :class="tones[value]">{{ labels[value] || value }}</text></template>
