<script setup lang="ts">
import { computed } from 'vue'
import { useAuth } from '../stores/auth'

const props = defineProps<{ title: string; tab?: string; back?: boolean; subtitle?: string }>()
const auth = useAuth()
const tabs = computed(() => auth.user?.role === 'driver'
  ? [{ key: 'home', text: '首页', icon: 'home', path: 'driver/home' },
    { key: 'records', text: '记录', icon: 'list', path: 'driver/records' },
    { key: 'reimbursements', text: '报销', icon: 'wallet', path: 'driver/reimbursements' },
    { key: 'profile', text: '我的', icon: 'person', path: 'common/profile' }]
  : [{ key: 'home', text: '首页', icon: 'home', path: 'owner/home' },
    { key: 'vehicles', text: '车辆', icon: 'flag', path: 'owner/vehicles' },
    { key: 'bills', text: '账单', icon: 'wallet', path: 'owner/bills' },
    { key: 'approvals', text: '报销', icon: 'wallet', path: 'owner/approvals' },
    { key: 'profile', text: '我的', icon: 'person', path: 'common/profile' }])
const topInset = uni.getSystemInfoSync().statusBarHeight || 0
let headerInset = topInset
// #ifdef MP-WEIXIN
const capsule = uni.getMenuButtonBoundingClientRect()
headerInset = Math.max(topInset, capsule.top - 5)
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
      <view class="topbar-inner">
        <button role="button" v-if="back" class="header-icon" aria-label="返回" @click="navigateBack"><uni-icons aria-hidden="true" type="left" size="21" color="#1b4c3b" /></button>
        <view v-else class="mast"><text class="binding" /><text>FleetOps</text></view>
        <view class="header-text">
          <view class="header-title">{{ title }}</view>
          <view v-if="subtitle" class="header-meta">{{ subtitle }}</view>
        </view>
      </view>
    </view>
    <view class="shell-inner"><slot /></view>
    <view v-if="tab" class="bottom-bar">
      <view class="bottom-inner">
        <button role="button" v-for="item in tabs" :key="item.key" :class="{ active: tab === item.key }" class="nav-item" @click="navigate(item.path, item.key)">
          <view class="nav-icon"><uni-icons aria-hidden="true" :type="item.icon" size="21" :color="tab === item.key ? '#a64a29' : '#636b6d'" /></view>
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
.topbar-inner { min-height:48px; display:flex; align-items:center; gap:14px; padding:0 var(--gutter); }
.header-title { font-size:15px; font-weight:600; }
.mast + .header-text { border-left:1px solid var(--line); padding-left:12px; color:var(--muted); }
.header-icon { width:34px; min-height:44px; display:flex; align-items:center; }
.bottom-bar { position:fixed; bottom:0; left:0; right:0; border-top:1px solid var(--line); z-index:10; background:var(--paper); padding-bottom:env(safe-area-inset-bottom); }
.bottom-inner { display:flex; }
.nav-item { flex:1; min-height:57px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:1px; color:var(--muted); font-size:12px; }
.nav-icon { line-height:23px; }
.nav-item.active { color:var(--mark); font-weight:700; }
</style>
