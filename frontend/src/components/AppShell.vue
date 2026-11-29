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
    { key: 'approvals', text: '审批', icon: 'checkbox', path: 'owner/approvals' },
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
        <view v-else class="brand-mark"><uni-icons aria-hidden="true" type="flag-filled" size="17" color="#fff" /></view>
        <view class="header-text">
          <view class="header-title">{{ title }}</view>
          <view v-if="subtitle" class="header-meta">{{ subtitle }}</view>
        </view>
        <view v-if="tab" class="role-mark">{{ auth.user?.role === 'driver' ? '司机端' : '老板端' }}</view>
      </view>
    </view>
    <view class="shell-inner"><slot /></view>
    <view v-if="tab" class="bottom-bar">
      <view class="bottom-inner">
        <button role="button" v-for="item in tabs" :key="item.key" :class="{ active: tab === item.key }" class="nav-item" @click="navigate(item.path, item.key)">
          <view class="nav-icon"><uni-icons aria-hidden="true" :type="item.icon" size="21" :color="tab === item.key ? '#16593f' : '#61756c'" /></view>
          <text>{{ item.text }}</text>
        </button>
      </view>
    </view>
  </view>
</template>

<style scoped>
.app-shell { min-height: 100vh; }
.has-tabs { padding-bottom: calc(68px + env(safe-area-inset-bottom)); }
.topbar { position: sticky; top: 0; z-index: 8; background: #fbfdfa; border-bottom: 1px solid #e3ebe4; }
.topbar-inner { max-width: 720px; margin: 0 auto; min-height: 58px; display: flex; align-items: center; padding: 8px 16px; gap: 9px; }
.header-title { font-size: 18px; font-weight: 800; letter-spacing: -.25px; }
.header-meta { color: #6b7e73; font-size: 11px; line-height: 1.2; }
.header-icon, .brand-mark { width: 35px; height: 35px; display: flex; align-items: center; justify-content: center; border-radius: 10px; }
.brand-mark { background: #16583f; }
.header-icon { background: #eaf2ec; }
.role-mark { margin-left: auto; color: #32674f; background: #e5f1e9; padding: 4px 8px; border-radius: 6px; font-size: 11px; }
.shell-inner { max-width: 720px; margin: 0 auto; }
.bottom-bar { position: fixed; z-index: 10; left: 0; right: 0; bottom: 0; padding-bottom: env(safe-area-inset-bottom); border-top: 1px solid #dfe9e1; background: #fff; }
.bottom-inner { display: flex; max-width: 720px; margin: 0 auto; align-items: center; min-height: 62px; padding: 3px 9px; }
.nav-item { flex: 1; color: #61756c; display: flex; flex-direction: column; align-items: center; justify-content: center; font-size: 11px; gap: 1px; min-height: 50px; }
.nav-icon { width: 42px; height: 27px; border-radius: 8px; display: flex; align-items: center; justify-content: center; }
.nav-item.active { color: #16593f; font-weight: 750; }
.nav-item.active .nav-icon { background: #e6f1e9; }
/* #ifdef MP-WEIXIN */
.role-mark { margin-left: 4px; }
/* #endif */
</style>
