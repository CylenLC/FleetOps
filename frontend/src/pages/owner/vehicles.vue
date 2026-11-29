<script setup lang="ts">
import { ref } from 'vue'
import { onPullDownRefresh, onReachBottom, onShow } from '@dcloudio/uni-app'
import AppShell from '../../components/AppShell.vue'
import EmptyState from '../../components/EmptyState.vue'
import StatusPill from '../../components/StatusPill.vue'
import { requireRole } from '../../stores/auth'
import { labels, openPage } from '../../utils/domain'
import { usePaged } from '../../utils/paging'

const q = ref('')
const status = ref('')
const { items, loading, error, more, load, count } = usePaged(() => '/vehicles', () => ({ q: q.value, status: status.value }))
async function refresh() { if (requireRole('owner')) await load(); uni.stopPullDownRefresh() }
onShow(refresh)
onPullDownRefresh(refresh)
onReachBottom(() => load(false))
</script>
<template>
  <AppShell title="车辆" tab="vehicles">
    <view class="page-content stack">
      <view class="between"><view><view class="big-title">车辆档案</view><text class="small subtle">共 {{ count }} 辆</text></view><button role="button" class="btn compact primary" @click="openPage('common/form', { kind: 'vehicles' })">新增车辆</button></view>
      <view class="card stack">
        <view class="flex"><input v-model="q" class="field-input grow" aria-label="搜索车牌" placeholder="搜索车牌" confirm-type="search" @confirm="load()" /><button role="button" class="btn compact" @click="load()">搜索</button></view>
        <view class="filters"><button role="button" v-for="key in ['', 'active', 'repair', 'inactive']" :key="key" class="filter" :class="{ selected: status === key }" @click="status = key; load()">{{ labels[key] || '全部' }}</button></view>
      </view>
      <EmptyState :busy="loading" :error="error" :empty="!items.length" message="暂无车辆，点击新增车辆开始建档" @retry="load(!items.length)" />
      <button role="button" v-for="row in items" :key="row.id" class="card vehicle-row" @click="openPage('common/detail', { kind: 'vehicles', id: row.id })">
        <view class="icon-box"><uni-icons aria-hidden="true" type="flag" size="22" color="#28694f" /></view><view class="grow"><view class="title">{{ row.plate }}</view><text class="small subtle truncate">{{ [row.brand, row.model, row.driver_name || '未分配司机'].filter(Boolean).join(' · ') }}</text></view>
        <StatusPill :value="row.status" /><uni-icons aria-hidden="true" type="right" size="14" color="#6d8276" />
      </button>
      <button role="button" v-if="more && !loading" class="btn" @click="load(false)">加载更多</button>
    </view>
  </AppShell>
</template>
<style scoped>.vehicle-row { text-align: left; width: 100%; display: flex; align-items: center; gap: 10px; }</style>
