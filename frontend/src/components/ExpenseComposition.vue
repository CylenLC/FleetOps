<script setup lang="ts">
import { computed, ref } from 'vue'
import FleetIcon from './FleetIcon.vue'
import { expenseIcon, money, type RecordData } from '../utils/domain'
import { categoryColor, categoryShare } from '../utils/chart'
import { openLedger, type Report } from '../utils/report'

const props = defineProps<{ report: Report; scope?: RecordData }>()
const expanded = ref(false)
const previewCount = 8
const categories = computed(() => [...props.report.categories].sort((a, b) => b.amount_fen - a.amount_fen || a.id - b.id))
const shown = computed(() => expanded.value ? categories.value : categories.value.slice(0, previewCount))
function width(amount: number) {
  return (props.report.expense_fen > 0 ? 100 * amount / props.report.expense_fen : 0) + '%'
}
</script>

<template>
  <view class="expense-composition">
    <text class="title">费用构成</text>
    <view class="between composition-total">
      <text class="small subtle">经营费用合计</text><text class="number money-total">¥{{ money(report.expense_fen) }}</text>
    </view>
    <view v-if="report.expense_fen > 0 && categories.length" class="composition-band" aria-hidden="true">
      <view v-for="item in categories" :key="item.id"
        :style="{ width: width(item.amount_fen), backgroundColor: categoryColor(item.id, item.code) }" />
    </view>
    <button v-for="item in shown" :key="item.id" role="button" class="composition-row row"
      hover-class="viz-row-feedback"
      @click="openLedger('expenses', report, { ...scope, category_id: item.id, categoryName: item.name })">
      <FleetIcon :name="expenseIcon(item.code)" :size="18" />
      <view class="grow row-body">
        <view class="between"><text class="category-name">{{ item.name }}</text><text class="number">¥{{ money(item.amount_fen) }}</text></view>
        <view class="between small subtle">
          <view class="track"><view class="fill" :style="{ width: width(item.amount_fen), backgroundColor: categoryColor(item.id, item.code) }" /></view>
          <text class="share number">{{ categoryShare(item.share_bps, item.amount_fen) }}</text>
        </view>
      </view>
      <FleetIcon name="chevron-right" :size="14" />
    </button>
    <button v-if="categories.length > previewCount" role="button" class="text-link expand-categories"
      @click="expanded = !expanded">{{ expanded ? '收起类别' : '展开其余 ' + (categories.length - previewCount) + ' 类' }}</button>
    <view v-if="!categories.length" class="empty">此期间暂无已入账费用</view>
  </view>
</template>

<style scoped>
.composition-total { margin-top:6px; flex-wrap:wrap; gap:2px 8px; }
.composition-total .number { font-size:clamp(20px, 5.5vw, 27px); overflow-wrap:anywhere; }
.composition-band { display:flex; height:11px; overflow:hidden; border-radius:3px; margin:8px 0 12px; background:var(--chart-track); }
.composition-band view { flex-shrink:0; height:100%; }
.composition-row { min-height:60px; width:100%; gap:9px; }
.row-body .between { align-items:baseline; gap:7px; }
.category-name { overflow-wrap:anywhere; min-width:0; }
.row-body .number { text-align:right; flex:none; }
.track { height:6px; flex:1; background:var(--chart-track); border-radius:2px; overflow:hidden; align-self:center; }
.fill { height:100%; border-radius:2px; }
.share { flex:none; min-width:48px; text-align:right; }
.expand-categories { color:var(--mark); }
</style>
