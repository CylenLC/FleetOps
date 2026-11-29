<script setup lang="ts">
import { money, openPage, type RecordData } from '../utils/domain'
import StatusPill from './StatusPill.vue'
defineProps<{ row: RecordData }>()
</script>
<template>
  <button role="button" class="row income-row" @click="openPage('common/detail', { kind: 'incomes', id: row.id })">
    <view class="icon-box"><uni-icons aria-hidden="true" type="wallet" size="19" color="#23674f" /></view>
    <view class="row-main">
      <text class="strong truncate">{{ row.customer_name }}</text>
      <text class="subtle small truncate">{{ row.plate }} · {{ row.trip_date }}</text>
    </view>
    <view class="right"><view class="number">¥{{ money(row.total_fen) }}</view><StatusPill :value="row.receipt_status" /></view>
  </button>
</template>
<style scoped>.income-row { width: 100%; }</style>
