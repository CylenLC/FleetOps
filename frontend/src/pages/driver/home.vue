<script setup lang="ts">
import { ref } from 'vue'
import { onPullDownRefresh, onShow } from '@dcloudio/uni-app'
import { api } from '../../api/http'
import AppShell from '../../components/AppShell.vue'
import EmptyState from '../../components/EmptyState.vue'
import ExpenseRow from '../../components/ExpenseRow.vue'
import { requireRole } from '../../stores/auth'
import { errorMessage, openPage, type RecordData } from '../../utils/domain'

const data = ref<RecordData>()
const busy = ref(false)
const error = ref('')
async function load() {
  if (!requireRole('driver')) return
  busy.value = true
  error.value = ''
  try { data.value = await api('/stats/driver') } catch (e) { error.value = errorMessage(e) }
  finally { busy.value = false; uni.stopPullDownRefresh() }
}
onShow(load)
onPullDownRefresh(load)
</script>
<template>
  <AppShell title="我的费用" tab="home">
    <view class="page-content stack">
      <EmptyState :busy="busy && !data" :error="error" @retry="load" />
      <template v-if="data">
        <view class="between"><text class="subtle">当前车辆</text><text class="strong">{{ data.vehicle?.plate || '未分配车辆' }}</text></view>
        <button role="button" class="btn primary entry" :disabled="!data.vehicle" @click="openPage('common/form', { kind: 'expenses' })">记一笔费用</button>
        <text v-if="!data.vehicle" class="subtle">请联系老板分配车辆后登记费用。</text>
        <view class="card">
          <view class="between"><text class="title">最近费用</text><button role="button" class="btn compact" @click="openPage('driver/records')">全部记录</button></view>
          <ExpenseRow v-for="row in data.recent.slice(0, 3)" :key="row.id" :row="row" />
          <view v-if="!data.recent.length" class="empty">还没有费用记录</view>
        </view>
      </template>
    </view>
  </AppShell>
</template>
<style scoped>.entry { width:100%; min-height:56px; font-size:18px; }</style>
