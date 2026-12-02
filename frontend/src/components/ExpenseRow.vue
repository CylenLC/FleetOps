<script setup lang="ts">
import { money, openPage, reimburseLabel, type RecordData } from '../utils/domain'
import StatusPill from './StatusPill.vue'
defineProps<{ row: RecordData; owner?: boolean; showDate?: boolean }>()
</script>
<template>
  <button role="button" class="row expense-row" @click="openPage('common/detail', { kind: 'expenses', id: row.id })">
    <view class="row-main">
      <text class="strong truncate">{{ row.category_name }}<text v-if="owner && row.driver_name"> · {{ row.driver_name }}</text></text>
      <text class="subtle small truncate">{{ row.plate }}<text v-if="showDate"> · {{ row.occurred_on }}</text></text>
    </view>
    <view class="right">
      <view class="number">¥{{ money(row.amount_fen) }}</view>
      <view class="flex row-status"><StatusPill v-if="row.reimbursement_status === 'none'" :value="row.status" /><StatusPill v-else :value="reimburseLabel(row.reimbursement_status)" /></view>
    </view>
  </button>
</template>
<style scoped>
.expense-row { width: 100%; }
.row-status { gap: 3px; justify-content: flex-end; }
</style>
