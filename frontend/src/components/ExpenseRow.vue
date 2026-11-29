<script setup lang="ts">
import { categoryIcon, money, openPage, reimburseLabel, type RecordData } from '../utils/domain'
import StatusPill from './StatusPill.vue'
defineProps<{ row: RecordData; owner?: boolean }>()
</script>
<template>
  <button role="button" class="row expense-row" @click="openPage('common/detail', { kind: 'expenses', id: row.id })">
    <view class="icon-box"><uni-icons aria-hidden="true" :type="categoryIcon[row.category_code] || 'compose'" size="19" color="#23674f" /></view>
    <view class="row-main">
      <text class="strong truncate">{{ row.category_name }}<text v-if="owner && row.driver_name"> · {{ row.driver_name }}</text></text>
      <text class="subtle small truncate">{{ row.plate }} · {{ row.occurred_on }}</text>
    </view>
    <view class="right">
      <view class="number">¥{{ money(row.amount_fen) }}</view>
      <view class="flex row-status"><StatusPill :value="row.status" /><StatusPill v-if="row.reimbursement_status !== 'none'" :value="reimburseLabel(row.reimbursement_status)" /></view>
    </view>
  </button>
</template>
<style scoped>
.expense-row { width: 100%; }
.row-status { gap: 3px; justify-content: flex-end; }
</style>
