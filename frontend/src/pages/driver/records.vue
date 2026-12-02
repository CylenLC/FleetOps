<script setup lang="ts">
import { ref } from 'vue'
import { onPullDownRefresh, onReachBottom, onShow } from '@dcloudio/uni-app'
import AppShell from '../../components/AppShell.vue'
import LedgerList from '../../components/LedgerList.vue'
import { requireRole } from '../../stores/auth'
import { openPage } from '../../utils/domain'

const ledger = ref<InstanceType<typeof LedgerList>>()
async function refresh() { if (requireRole('driver')) await ledger.value?.refresh(); uni.stopPullDownRefresh() }
onShow(refresh)
onPullDownRefresh(refresh)
onReachBottom(() => ledger.value?.next())
</script>
<template>
  <AppShell title="记录" tab="records">
    <view class="page-content stack">
      <view class="between"><view class="big-title">费用流水</view><button role="button" class="btn compact primary" @click="openPage('common/form', { kind: 'expenses' })">新增费用</button></view>
      <LedgerList ref="ledger" kind="expenses" />
    </view>
  </AppShell>
</template>
