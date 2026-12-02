<script setup lang="ts">
import { computed, ref } from 'vue'
import { onLoad, onPullDownRefresh, onReachBottom, onShow } from '@dcloudio/uni-app'
import AppShell from '../../components/AppShell.vue'
import LedgerList from '../../components/LedgerList.vue'
import { requireRole } from '../../stores/auth'
import { openPage } from '../../utils/domain'
const kind = ref<'incomes' | 'expenses'>('incomes')
const outstanding = ref(false)
const scope = computed(() => outstanding.value ? { status: 'outstanding' } : undefined)
const ledger = ref<InstanceType<typeof LedgerList>>()
onLoad(query => {
  if (query?.kind === 'expenses') kind.value = 'expenses'
  else if (query?.outstanding === '1') outstanding.value = true
})
async function refresh() { if (requireRole('owner')) await ledger.value?.refresh(); uni.stopPullDownRefresh() }
onShow(refresh)
onPullDownRefresh(refresh)
onReachBottom(() => ledger.value?.next())
</script>
<template>
  <AppShell title="账单" tab="bills">
    <view class="page-content stack">
      <view class="between bills-tools">
        <view class="filters">
          <button role="button" class="filter" :class="{ selected: kind === 'incomes' }" @click="kind = 'incomes'; outstanding = false">运输收入</button>
          <button role="button" class="filter" :class="{ selected: kind === 'expenses' }" @click="kind = 'expenses'; outstanding = false">经营费用</button>
        </view>
        <button role="button" class="btn primary compact add-bill" @click="openPage('common/form', { kind })">{{ kind === 'incomes' ? '录入收入' : '录入费用' }}</button>
      </view>
      <button v-if="kind === 'incomes'" role="button" class="filter outstanding" :class="{ selected: outstanding }" @click="outstanding = !outstanding">只看待收款</button>
      <LedgerList ref="ledger" :kind="kind" :scope="scope" owner />
    </view>
  </AppShell>
</template>

<style scoped>
.bills-tools { border-bottom:1px solid var(--line); }
.add-bill { flex:none; white-space:nowrap; }
.outstanding { align-self:flex-start; min-height:44px; font-size:13px; }
</style>
