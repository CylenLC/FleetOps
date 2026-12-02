<script setup lang="ts">
import { ref } from 'vue'
import { onLoad, onPullDownRefresh, onReachBottom, onShow } from '@dcloudio/uni-app'
import { api } from '../../api/http'
import AppShell from '../../components/AppShell.vue'
import EmptyState from '../../components/EmptyState.vue'
import LedgerList from '../../components/LedgerList.vue'
import { requireRole } from '../../stores/auth'
import { errorMessage, money, type RecordData } from '../../utils/domain'

const ledger = ref<InstanceType<typeof LedgerList>>()
const data = ref<RecordData>()
const error = ref('')
const busy = ref(false)
const history = ref(true)
onLoad(query => { if (query?.tab === 'pending') history.value = false })
const pendingScope = { reimbursement: 'pending' }
async function refresh() {
  if (!requireRole('driver')) return
  busy.value = true
  error.value = ''
  try {
    const [result] = await Promise.all([api('/stats/driver'), ledger.value?.refresh()])
    data.value = result
  } catch (e) { error.value = errorMessage(e) }
  finally { busy.value = false; uni.stopPullDownRefresh() }
}
onShow(refresh)
onPullDownRefresh(refresh)
onReachBottom(() => ledger.value?.next())
</script>
<template>
  <AppShell title="报销" tab="reimbursements">
    <view class="page-content stack">
      <view class="big-title">我的报销</view>
      <EmptyState :busy="busy" :error="error" @retry="refresh" />
      <view v-if="data" class="ledger-head">
        <view class="field-label">待报销</view><view class="number money-total pending-sum">¥{{ money(data.pending_reimbursement_fen) }}</view>
        <view class="between row"><text>累计个人垫付</text><text class="number">¥{{ money(data.advance_fen) }}</text></view>
        <view class="between row"><text>已报销</text><text class="number">¥{{ money(data.reimbursed_fen) }}</text></view>
      </view>
      <view class="filters"><button role="button" class="filter" :class="{ selected: !history }" @click="history = false">待报销记录</button><button role="button" class="filter" :class="{ selected: history }" @click="history = true">报销历史</button></view>
      <LedgerList ref="ledger" :kind="history ? 'reimbursements' : 'expenses'" :scope="history ? undefined : pendingScope" />
    </view>
  </AppShell>
</template>

<style scoped>.pending-sum { font-size:30px; margin:4px 0 9px; }</style>
