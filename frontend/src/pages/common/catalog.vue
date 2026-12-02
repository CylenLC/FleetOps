<script setup lang="ts">
import FleetIcon from '../../components/FleetIcon.vue'
import { computed, ref } from 'vue'
import { onLoad, onPullDownRefresh, onReachBottom, onShow } from '@dcloudio/uni-app'
import AppShell from '../../components/AppShell.vue'
import EmptyState from '../../components/EmptyState.vue'
import { requireRole } from '../../stores/auth'
import { expenseIcon, openPage } from '../../utils/domain'
import { usePaged } from '../../utils/paging'

const kind = ref('drivers')
const names: Record<string, string> = { drivers: '司机', customers: '客户', categories: '费用分类' }
const title = computed(() => names[kind.value] + '管理')
const q = ref('')
const { items, count, more, loading, error, load } = usePaged(() => '/' + kind.value, () => ({ q: q.value }))
onLoad(options => { if (options?.kind && names[options.kind]) kind.value = options.kind })
async function refresh() { if (requireRole('owner')) await load(); uni.stopPullDownRefresh() }
onShow(refresh)
onPullDownRefresh(refresh)
onReachBottom(() => load(false))
function open(id?: number) { openPage(id && kind.value === 'drivers' ? 'common/detail' : 'common/form', { kind: kind.value, id }) }
</script>
<template>
  <AppShell :title="title" back>
    <view class="page-content stack">
      <view class="between"><text class="big-title">{{ names[kind] }}名录</text><button role="button" class="btn primary compact" @click="open()">新增{{ names[kind] }}</button></view>
      <view class="card stack">
        <view class="flex"><input v-model="q" class="field-input grow" aria-label="搜索" :placeholder="'搜索' + names[kind]" confirm-type="search" @confirm="load()" /><button role="button" class="btn compact" @click="load()">搜索</button></view>
        <text class="small subtle">共 {{ count }} 条</text>
      </view>
      <view class="card">
        <button role="button" v-for="row in items" :key="row.id" class="row catalog-row" @click="open(row.id)">
          <FleetIcon :name="kind === 'categories' ? expenseIcon(row.code) : kind === 'drivers' ? 'person' : 'records'" :size="18" /><view class="row-main"><view class="strong">{{ row.name }}</view><view v-if="kind !== 'categories'" class="small subtle">{{ [row.phone, row.vehicle?.plate || row.username].filter(Boolean).join(' · ') }}</view></view>
          <text class="pill" :class="row.active ? 'good' : 'wait'">{{ row.active ? '已启用' : '已停用' }}</text><FleetIcon name="chevron-right" :size="14" />
        </button>
        <EmptyState :busy="loading" :error="error" :empty="!items.length" @retry="load(!items.length)" />
      </view>
      <button role="button" v-if="more && !loading" class="btn" @click="load(false)">加载更多</button>
    </view>
  </AppShell>
</template>
<style scoped>.catalog-row { width: 100%; }</style>
