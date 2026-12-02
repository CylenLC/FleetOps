<script setup lang="ts">
import FleetIcon from './FleetIcon.vue'
import { money, openPage, type RecordData } from '../utils/domain'
import StatusPill from './StatusPill.vue'
defineProps<{ row: RecordData; hidePlate?: boolean }>()
</script>
<template>
  <button role="button" class="row ledger-row" @click="openPage('common/detail', { kind: 'incomes', id: row.id })">
    <FleetIcon name="income" :size="18" />
    <view class="row-main">
      <text class="strong truncate">{{ row.customer_name }}</text>
      <text v-if="!hidePlate" class="subtle small truncate">{{ row.plate }}</text>
    </view>
    <view class="ledger-amount"><view class="number">¥{{ money(row.total_fen) }}</view><StatusPill :value="row.receipt_status" /></view>
  </button>
</template>
