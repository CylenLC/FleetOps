<script setup lang="ts">
import FleetIcon from './FleetIcon.vue'
import { expenseIcon, money, openPage, reimburseLabel, type RecordData } from '../utils/domain'
import StatusPill from './StatusPill.vue'
defineProps<{ row: RecordData; owner?: boolean; hidePlate?: boolean }>()
</script>
<template>
  <button role="button" class="row ledger-row" @click="openPage('common/detail', { kind: 'expenses', id: row.id })">
    <FleetIcon :name="expenseIcon(row.category_code)" :size="18" />
    <view class="row-main">
      <text class="strong truncate">{{ row.category_name }}<text v-if="owner && row.driver_name"> · {{ row.driver_name }}</text></text>
      <text v-if="!hidePlate" class="subtle small truncate">{{ row.plate }}</text>
    </view>
    <view class="ledger-amount">
      <view class="number">¥{{ money(row.amount_fen) }}</view>
      <view><StatusPill v-if="row.reimbursement_status === 'none'" :value="row.status" /><StatusPill v-else :value="reimburseLabel(row.reimbursement_status)" /></view>
    </view>
  </button>
</template>
