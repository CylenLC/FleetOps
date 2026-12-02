<script setup lang="ts">
import { computed, getCurrentInstance, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { chartColors, chartHeight, dateLabels, trendLayout, trendValue } from '../utils/chart'
import { rangeText, type Bucket } from '../utils/report'

const props = defineProps<{ id: string; points: Bucket[]; grain: string; compact?: boolean }>()
const emit = defineEmits<{ select: [Bucket | undefined] }>()
const instance = getCurrentInstance()?.proxy
const pageSize = 32
const page = ref(0)
const selected = ref(-1)
const unitLabel = ref('')
const pageCount = computed(() => Math.max(1, Math.ceil(props.points.length / pageSize)))
const points = computed(() => props.compact ? props.points.slice(-16) : props.points.slice(page.value * pageSize, (page.value + 1) * pageSize))
const ranges = computed(() => points.value.map(point => rangeText(point.start, point.end)))
const height = computed(() => chartHeight(points.value.length, !!props.compact))
type ChartRect = { left: number; top: number; width: number }
type Touch = { x: number; y: number }
let rect: ChartRect | undefined
let timer: ReturnType<typeof setTimeout> | undefined
let revision = 0
let gesture: { origin: Touch; direction?: 'horizontal' | 'vertical' } | undefined

function measure(callback: (box: ChartRect) => void) {
  uni.createSelectorQuery().in(instance).select('#' + props.id).boundingClientRect((value: any) => {
    if (value?.width) callback(value)
  }).exec()
}

function stroke(context: UniApp.CanvasContext, x: number, y: number, toX: number, toY: number, color: string, width = 1) {
  context.beginPath()
  context.setStrokeStyle(color)
  context.setLineWidth(width)
  context.moveTo(x, y)
  context.lineTo(toX, toY)
  context.stroke()
}

function column(context: UniApp.CanvasContext, x: number, top: number, width: number, zero: number, color: string) {
  if (zero <= top) return
  const radius = Math.min(3, width / 2, (zero - top) / 2)
  context.beginPath()
  context.moveTo(x, zero)
  context.lineTo(x, top + radius)
  context.quadraticCurveTo(x, top, x + radius, top)
  context.lineTo(x + width - radius, top)
  context.quadraticCurveTo(x + width, top, x + width, top + radius)
  context.lineTo(x + width, zero)
  context.closePath()
  context.setFillStyle(color)
  context.fill()
}

function paint() {
  if (!rect || !points.value.length) return
  const source = points.value
  const plot = trendLayout(source, rect.width, !!props.compact)
  const context = uni.createCanvasContext(props.id, instance)
  const { axis, left, right, top, bottom, x, y, zero, barWidth, gap } = plot
  unitLabel.value = axis.label
  context.setFontSize(10)
  context.setTextBaseline('middle')
  context.setTextAlign('right')
  for (const tick of axis.ticks) {
    const level = y(tick.value)
    stroke(context, left, level, right, level, tick.value === 0 ? chartColors.zero : chartColors.grid)
    context.setFillStyle(chartColors.secondary)
    context.fillText(tick.label, left - 6, level)
  }
  if (selected.value >= 0) stroke(context, x(selected.value), top, x(selected.value), bottom, chartColors.reference)
  if (!props.compact) {
    source.forEach((point, index) => {
      context.setGlobalAlpha(selected.value < 0 || index === selected.value ? 1 : .58)
      const income = trendValue(point, 'income_fen')
      const expense = trendValue(point, 'expense_fen')
      if (income !== null && income > 0) column(context, x(index) - gap / 2 - barWidth, y(income / axis.divisor), barWidth, zero, chartColors.income)
      if (expense !== null && expense > 0) column(context, x(index) + gap / 2, y(expense / axis.divisor), barWidth, zero, chartColors.cost)
    })
    context.setGlobalAlpha(1)
  }

  context.beginPath()
  context.setStrokeStyle(chartColors.balance)
  context.setLineWidth(1.8)
  let continues = false
  source.forEach((point, index) => {
    const balance = trendValue(point, 'balance_fen')
    if (balance === null) { continues = false; return }
    if (continues) context.lineTo(x(index), y(balance / axis.divisor))
    else context.moveTo(x(index), y(balance / axis.divisor))
    continues = true
  })
  context.stroke()
  source.forEach((point, index) => {
    const balance = trendValue(point, 'balance_fen')
    if (balance === null) return
    const active = index === selected.value
    const isolated = !source[index - 1] || trendValue(source[index - 1], 'balance_fen') === null
    if (!active && source.length > 12 && !isolated) return
    const level = y(balance / axis.divisor)
    context.beginPath()
    context.arc(x(index), level, active ? 4.4 : 2.2, 0, 2 * Math.PI)
    context.setFillStyle(chartColors.balance)
    context.fill()
    if (active) {
      context.setStrokeStyle(chartColors.paper)
      context.setLineWidth(1.4)
      context.stroke()
    }
  })

  context.setTextAlign('center')
  context.setFillStyle(chartColors.secondary)
  for (const label of dateLabels(source, props.grain, right - left)) {
    const center = Math.max(label.label.length * 2.8 + 1, Math.min(rect.width - label.label.length * 2.8 - 1, x(label.index)))
    context.fillText(label.label, center, bottom + 13)
  }
  context.draw()
}

function schedulePaint() {
  if (timer !== undefined) return
  timer = setTimeout(() => { timer = undefined; paint() }, 16)
}
function refresh() {
  const current = ++revision
  void nextTick(() => measure(box => {
    if (current !== revision) return
    rect = box
    schedulePaint()
  }))
}
function select(index: number) {
  const point = points.value[index]
  if (!point || selected.value === index) return
  selected.value = index
  emit('select', point)
  schedulePaint()
}
function selectX(x: number, box: ChartRect, clamp = false) {
  if (!points.value.length) return
  const plot = trendLayout(points.value, box.width, !!props.compact)
  const local = x - box.left
  if (!clamp && (local < plot.left - 4 || local >= plot.right + 4)) return
  const index = Math.floor((local - plot.left) / plot.slot)
  select(Math.max(0, Math.min(points.value.length - 1, index)))
}
function touchPoint(event: any): Touch | undefined {
  const touch = event.changedTouches?.[0] ?? event.touches?.[0] ?? event.detail
  const x = touch?.clientX ?? touch?.x
  const y = touch?.clientY ?? touch?.y
  if (typeof x === 'number' && typeof y === 'number') return { x, y }
}
function tap(event: unknown) {
  const point = touchPoint(event)
  if (point) measure(box => selectX(point.x, box))
}
function start(event: unknown) {
  const origin = touchPoint(event)
  if (!origin) return
  const active = { origin }
  gesture = active
  measure(box => { if (gesture === active) rect = box })
}
function move(event: unknown) {
  const point = touchPoint(event)
  if (!gesture || !point || !rect) return
  const horizontal = Math.abs(point.x - gesture.origin.x)
  const vertical = Math.abs(point.y - gesture.origin.y)
  if (!gesture.direction && Math.max(horizontal, vertical) >= 7) {
    gesture.direction = horizontal > vertical * 1.2 ? 'horizontal' : 'vertical'
  }
  if (gesture.direction === 'horizontal') selectX(point.x, rect, true)
}
function cancel() { gesture = undefined }
function end(event: unknown) {
  if (gesture?.direction === 'horizontal') move(event)
  gesture = undefined
}

watch(() => props.points, () => { page.value = pageCount.value - 1 }, { immediate: true })
watch(points, () => {
  selected.value = -1
  emit('select', undefined)
  refresh()
})
watch(() => props.grain, refresh)
onMounted(() => { refresh(); uni.onWindowResize?.(refresh) })
onBeforeUnmount(() => {
  revision++
  uni.offWindowResize?.(refresh)
  if (timer !== undefined) clearTimeout(timer)
})
</script>

<template>
  <view v-if="points.length" class="trend-plot">
    <view class="between chart-meta"><text>{{ compact && points.length < props.points.length ? '最近 ' + points.length + ' 段' : '' }}</text><text>{{ unitLabel }}</text></view>
    <canvas :id="id" :canvas-id="id" class="chart" :style="{ height: height + 'px' }"
      @tap="tap" @touchstart="start" @touchmove="move" @touchend="end" @touchcancel="cancel" />
    <view v-if="!compact" class="between chart-controls">
      <view v-if="pageCount > 1" class="flex">
        <button role="button" class="text-link" :disabled="page === 0" @click="page--">上一段</button>
        <button role="button" class="text-link" :disabled="page >= pageCount - 1" @click="page++">下一段</button>
      </view>
      <picker :range="ranges" :value="Math.max(selected, 0)" @change="select(Number($event.detail.value))"><view class="text-link date-select">按日期查看 ›</view></picker>
    </view>
  </view>
  <view v-else class="empty">此期间暂无经营流水</view>
</template>

<style scoped>
.chart-meta { font-size:11px; color:var(--muted); min-height:14px; }
.chart { width:100%; display:block; touch-action:pan-y; }
.chart-controls { justify-content:flex-end; flex-wrap:wrap; gap:0 12px; }
.date-select { color:var(--mark); }
</style>
