<script setup lang="ts">
import FleetIcon from './FleetIcon.vue'
import { money, type RecordData } from '../utils/domain'
import { openLedger, percent, type Report } from '../utils/report'
defineProps<{ report: Report; scope?: RecordData }>()
</script>

<template>
  <view>
    <view class="between"><text class="title">费用构成</text><text class="small subtle">¥{{ money(report.expense_fen) }}</text></view>
    <button v-for="item in report.categories" :key="item.id" role="button" class="composition-row row"
      @click="openLedger('expenses', report, { ...scope, category_id: item.id, categoryName: item.name })">
      <view class="grow">
        <view class="between"><text>{{ item.name }}</text><text class="number">¥{{ money(item.amount_fen) }}</text></view>
        <view class="between small subtle">
          <view class="track"><view class="fill" :style="{ width: item.share_bps / 100 + '%' }" /></view><text class="share">{{ item.share_bps === 0 ? '<0.01%' : percent(item.share_bps) }}</text>
        </view>
      </view>
      <FleetIcon name="chevron-right" :size="14" />
    </button>
    <view v-if="!report.categories.length" class="empty">此期间暂无已入账费用</view>
  </view>
</template>

<style scoped>
.composition-row { min-height:57px; width:100%; gap:9px; }
.composition-row .number { flex:none; }
.track { height:4px; flex:1; background:var(--wash); margin-top:5px; }
.fill { height:100%; background:var(--chart-cost); }
.share { flex:none; min-width:43px; text-align:right; }
</style>
