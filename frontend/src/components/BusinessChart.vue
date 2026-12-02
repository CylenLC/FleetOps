<script setup lang="ts">
import { computed, getCurrentInstance, nextTick, onMounted, ref, watch } from 'vue'
import UCharts from '@qiun/ucharts'
import { rangeText, type Bucket } from '../utils/report'

const props = defineProps<{ id: string; points: Bucket[]; compact?: boolean }>()
const emit = defineEmits<{ select: [Bucket] }>()
const instance = getCurrentInstance()?.proxy
const pageSize = 32
const page = ref(0)
const pageCount = computed(() => Math.max(1, Math.ceil(props.points.length / pageSize)))
const points = computed(() => props.compact ? props.points.slice(-16) : props.points.slice(page.value * pageSize, (page.value + 1) * pageSize))
const ranges = computed(() => points.value.map(point => rangeText(point.start, point.end)))
const axis = computed(() => {
  const largest = points.value.reduce((max, point) => Math.max(max, point.income_fen, point.expense_fen, Math.abs(point.balance_fen)), 0)
  if (largest >= 10_000_000_000) return { divisor:10_000_000_000, label:'亿元' }
  if (largest >= 1_000_000) return { divisor:1_000_000, label:'万元' }
  return { divisor:100, label:'元' }
})
let chart: UCharts | undefined
let drawRevision = 0

function draw() {
  const ticket = ++drawRevision
  chart = undefined
  void nextTick(() => {
    if (!points.value.length) return
    const query = uni.createSelectorQuery().in(instance)
    query.select('#' + props.id).boundingClientRect((rect: any) => {
      if (!rect?.width || ticket !== drawRevision) return
      const source = points.value
      const unit = axis.value.divisor
      const values = (key: 'income_fen' | 'expense_fen' | 'balance_fen') => source.map(point => point[key] / unit)
      const line = { name: '经营结余', type: 'line', color: '#304858', data: values('balance_fen'),
        pointShape: 'circle', addPoint: source.length <= 10 }
      const series = props.compact ? [line] : [
        { name: '运输收入', type: 'column', color: '#317767', data: values('income_fen') },
        { name: '经营费用', type: 'column', color: '#b56a43', data: values('expense_fen') },
        line,
      ]
      const hasNegative = source.some(point => point.balance_fen < 0)
      chart = new UCharts({
        type: props.compact ? 'line' : 'mix', context: uni.createCanvasContext(props.id, instance),
        width: rect.width, height: rect.height, pixelRatio: 1,
        categories: source.map(point => point.date.length === 7 ? point.date.slice(2).replace('-', '.') : point.start.slice(5)), series,
        animation: false, background: '#fbfaf7', padding: [8, 12, 0, 2],
        fontColor: '#60696d', fontSize: 10, dataLabel: false, dataPointShape: source.length <= 10,
        legend: { show: false },
        xAxis: { disableGrid: true, labelCount: Math.min(source.length, 5), axisLineColor: '#d5d2cb' },
        yAxis: { gridType: 'dash', gridColor: '#e1dfd9', splitNumber: props.compact ? 2 : 4,
          data: [{ min: hasNegative ? undefined : 0,
            max: props.compact && hasNegative && source.every(point => point.balance_fen <= 0) ? 0 : undefined,
            title: axis.value.label }] },
        extra: { line: { width: 2 }, mix: { column: { width: 14, seriesGap: 2 }, line: { width: 2 } },
          markLine: { data: hasNegative ? [{ value: 0, lineColor: '#a39c91' }] : [] } },
      })
    }).exec()
  })
}
function select(index: number) {
  const point = points.value[index]
  if (point) emit('select', point)
}
function tap(event: any) {
  const touch = event.changedTouches?.[0] ?? event.detail
  const x = touch?.clientX ?? touch?.x
  const y = touch?.clientY ?? touch?.y
  if (typeof x !== 'number' || typeof y !== 'number') return
  const current = chart
  uni.createSelectorQuery().in(instance).select('#' + props.id).boundingClientRect((rect: any) => {
    if (!rect || !current || chart !== current) return
    const index = current.getCurrentDataIndex({ changedTouches: [{ x: x - rect.left, y: y - rect.top }] }).index
    if (typeof index === 'number' && index >= 0) select(index)
  }).exec()
}

watch(() => props.points, () => { page.value = pageCount.value - 1 }, { immediate: true })
watch(points, draw)
onMounted(draw)
</script>

<template>
  <view v-if="points.length">
    <view class="between chart-meta"><text>{{ compact && points.length < props.points.length ? '最近 ' + points.length + ' 段' : '' }}</text><text>{{ axis.label }}</text></view>
    <canvas :id="id" :canvas-id="id" class="chart" :class="{ compact }" @tap="tap" />
    <view v-if="!compact" class="between chart-controls">
      <view v-if="pageCount > 1" class="flex">
        <button role="button" class="text-link" :disabled="page === 0" @click="page--">上一段</button>
        <button role="button" class="text-link" :disabled="page >= pageCount - 1" @click="page++">下一段</button>
      </view>
      <picker :range="ranges" @change="select(Number($event.detail.value))"><view class="text-link date-select">按日期查看 ›</view></picker>
    </view>
  </view>
  <view v-else class="empty">此期间暂无经营流水</view>
</template>

<style scoped>
.chart-meta { font-size:11px; color:var(--muted); min-height:14px; }
.chart { width:100%; height:186px; display:block; }
.chart.compact { height:96px; }
.chart-controls { justify-content:flex-end; flex-wrap:wrap; gap:0 12px; }
.date-select { color:var(--mark); }
</style>
