<script setup lang="ts">
import FleetIcon from './FleetIcon.vue'
import { computed } from 'vue'
import { useAuth } from '../stores/auth'

const props = defineProps<{ title: string; tab?: string; back?: boolean }>()
const auth = useAuth()
const tabs = computed(() => auth.user?.role === 'driver'
  ? [{ key: 'home', text: '首页', icon: 'home', path: 'driver/home' },
    { key: 'records', text: '记录', icon: 'records', path: 'driver/records' },
    { key: 'reimbursements', text: '报销', icon: 'reimbursement', path: 'driver/reimbursements' },
    { key: 'profile', text: '我的', icon: 'person', path: 'common/profile' }]
  : [{ key: 'home', text: '首页', icon: 'home', path: 'owner/home' },
    { key: 'vehicles', text: '车辆', icon: 'vehicle', path: 'owner/vehicles' },
    { key: 'bills', text: '账单', icon: 'ledger', path: 'owner/bills' },
    { key: 'approvals', text: '报销', icon: 'reimbursement', path: 'owner/approvals' },
    { key: 'profile', text: '我的', icon: 'person', path: 'common/profile' }])
const { statusBarHeight = 0, windowWidth } = uni.getWindowInfo()
let headerInset = statusBarHeight
let headerReserve = 0
// #ifdef MP-WEIXIN
const capsule = uni.getMenuButtonBoundingClientRect()
if (capsule.width > 0) {
  headerInset = Math.max(statusBarHeight, capsule.top - Math.max(0, (48 - capsule.height) / 2))
  headerReserve = Math.max(0, windowWidth - capsule.left + 12)
}
// #endif
function navigate(path: string, key: string) {
  if (key !== props.tab) uni.reLaunch({ url: '/pages/' + path })
}
function navigateBack() {
  if (getCurrentPages().length > 1) uni.navigateBack()
  else if (auth.user) uni.reLaunch({ url: '/pages/' + auth.user.role + '/home' })
  else uni.reLaunch({ url: '/pages/common/login' })
}
</script>

<template>
  <view class="app-shell" :class="{ 'has-tabs': tab }">
    <view class="topbar" :style="{ paddingTop: headerInset + 'px' }">
      <view class="topbar-inner" :style="headerReserve ? { paddingRight: headerReserve + 'px' } : undefined">
        <button role="button" v-if="back" class="header-icon" aria-label="返回" @click="navigateBack"><FleetIcon name="chevron-left" :size="21" /></button>
        <view v-if="tab === 'home'" class="mast"><text class="binding" /><text>FleetOps</text></view>
        <view v-else class="header-title truncate">{{ title }}</view>
      </view>
    </view>
    <view class="shell-inner"><slot /></view>
    <view v-if="tab" class="bottom-bar">
      <view class="bottom-inner">
        <button role="button" v-for="item in tabs" :key="item.key" :class="{ active: tab === item.key }" class="nav-item" @click="navigate(item.path, item.key)">
          <FleetIcon :name="item.icon" :size="21" :accent="tab === item.key" />
          <text>{{ item.text }}</text>
        </button>
      </view>
    </view>
  </view>
</template>

<style scoped>
.app-shell { min-height:100vh; }
.has-tabs { padding-bottom:calc(62px + env(safe-area-inset-bottom)); }
.topbar { position:sticky; top:0; z-index:8; background:var(--paper); border-bottom:1px solid var(--line); }
.topbar-inner,.bottom-inner,.shell-inner { max-width:720px; margin:0 auto; }
.topbar-inner { min-height:48px; display:flex; align-items:center; gap:4px; padding:0 var(--gutter); }
.header-title { font-size:16px; font-weight:550; }
.header-icon { width:44px; min-height:44px; margin-left:-10px; flex:none; display:flex; align-items:center; justify-content:center; }
.bottom-bar { position:fixed; bottom:0; left:0; right:0; border-top:1px solid var(--line); z-index:10; background:var(--paper); padding-bottom:env(safe-area-inset-bottom); }
.bottom-inner { display:flex; }
.nav-item { flex:1; min-height:57px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:3px; color:var(--muted); font-size:12px; }
.nav-item.active { color:var(--mark); font-weight:600; }
</style>
