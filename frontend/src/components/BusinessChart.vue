<script setup lang="ts">
import { getCurrentInstance, nextTick, onMounted, watch } from 'vue'
import UCharts from '@qiun/ucharts'
import type { RecordData } from '../utils/domain'

const props = defineProps<{ id: string; type: 'line' | 'ring'; points: RecordData[] }>()
const instance = getCurrentInstance()?.proxy
const colors = ['#237455', '#d28d42', '#67a783', '#657c99', '#b9c572', '#996d83', '#89a5a1', '#675a7a']
function draw() {
  void nextTick(() => {
    if (!props.points.length) return
    const query = uni.createSelectorQuery().in(instance)
    query.select('#' + props.id).boundingClientRect((value: any) => {
      if (!value?.width) return
      const context = uni.createCanvasContext(props.id, instance)
      const trend = props.type === 'line'
      const categories = trend ? props.points.map(p => p.date.length === 10 ? p.date.slice(5) : p.date) : []
      const series = trend ? [
        { name: '收入', color: colors[0], data: props.points.map(p => p.income_fen / 100) },
        { name: '支出', color: colors[1], data: props.points.map(p => p.expense_fen / 100) },
      ] : [{ data: props.points.map((p, i) => ({ name: p.name, value: p.amount_fen / 100, color: colors[i % colors.length] })) }]
      new UCharts({
        type: props.type, context, width: value.width, height: value.height, pixelRatio: 1,
        categories, series, color: colors, animation: false, background: '#fbfaf7',
        padding: trend ? [12, 21, 7, 3] : [4, 4, 4, 4],
        fontColor: '#636b6d', fontSize: 10, dataLabel: false, dataPointShape: trend && categories.length <= 7, legend: { show: false },
        xAxis: { disableGrid: true, labelCount: Math.min(categories.length, 6), axisLineColor: '#e6eee8' },
        yAxis: { gridType: 'dash', gridColor: '#e5eee8', splitNumber: 4, data: [{ min: 0 }] },
        extra: { line: { width: 2 }, ring: { ringWidth: 24, border: true, borderWidth: 2, borderColor: '#fff' } },
      })
    }).exec()
  })
}
onMounted(draw)
watch(() => props.points, draw)
</script>
<template><canvas :id="id" :canvas-id="id" class="chart" :class="type" /></template>
<style scoped>
.chart { width: 100%; height: 174px; display: block; }
.ring { height: 140px; min-width: 110px; }
</style>
