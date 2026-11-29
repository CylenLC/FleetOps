<script setup lang="ts">
import { ref } from 'vue'
import { onPullDownRefresh, onShow } from '@dcloudio/uni-app'
import { api } from '../../api/http'
import AppShell from '../../components/AppShell.vue'
import { requireRole, useAuth } from '../../stores/auth'
import { errorMessage, openPage, type RecordData } from '../../utils/domain'

const auth = useAuth()
const vehicle = ref<RecordData | null>(null)
const company = ref<RecordData | null>(null)
const error = ref('')
const busy = ref(false)
let wechat = false
// #ifdef MP-WEIXIN
wechat = true
// #endif
const ownerLinks = [{ kind: 'drivers', name: '司机管理', icon: 'person', page: 'catalog' }, { kind: 'customers', name: '客户管理', icon: 'contact', page: 'catalog' },
  { kind: 'categories', name: '费用分类管理', icon: 'list', page: 'catalog' }, { kind: 'company', name: '公司基础信息', icon: 'home', page: 'form' }]
async function refresh() {
  if (!requireRole()) return
  error.value = ''
  try {
    await auth.refresh()
    if (auth.user?.role === 'driver') vehicle.value = (await api('/driver/vehicle')).vehicle
    else company.value = await api('/settings/company')
  } catch (e) { error.value = errorMessage(e) }
  finally { uni.stopPullDownRefresh() }
}
async function logout() {
  if (busy.value) return
  busy.value = true
  try { await api('/auth/logout', 'POST') } catch {}
  finally { auth.clear(); busy.value = false }
}
onShow(refresh)
onPullDownRefresh(refresh)
</script>
<template>
  <AppShell title="我的" tab="profile">
    <view class="page-content stack">
      <view class="card stack">
        <view class="flex"><view class="icon-box"><uni-icons aria-hidden="true" type="person-filled" size="24" color="#25684e" /></view><view><view class="title">{{ auth.user?.name }}</view><text class="small subtle">{{ auth.user?.role === 'owner' ? company?.name : '司机' }}</text></view></view>
        <view class="rule" />
        <view class="between"><text class="subtle">登录账号</text><text class="strong">{{ auth.user?.username }}</text></view>
        <template v-if="auth.user?.role === 'driver'"><view class="between"><text class="subtle">联系电话</text><text>{{ auth.user?.phone || '—' }}</text></view><view class="between"><text class="subtle">当前车辆</text><text>{{ vehicle?.plate || '未分配' }}</text></view></template>
      </view>
      <view v-if="error" class="inline-error between"><text>{{ error }}</text><button role="button" class="btn compact" @click="refresh">重试</button></view>
      <view class="card">
        <template v-if="auth.user?.role === 'owner'">
          <button role="button" v-for="item in ownerLinks" :key="item.kind" class="row profile-row" @click="openPage('common/' + item.page, { kind: item.kind })"><uni-icons aria-hidden="true" :type="item.icon" size="19" color="#326c53" /><text class="grow strong">{{ item.name }}</text><uni-icons aria-hidden="true" type="right" size="14" color="#6e8578" /></button>
        </template>
        <button role="button" class="row profile-row" @click="openPage('common/form', { kind: 'password' })"><uni-icons aria-hidden="true" type="locked" size="19" color="#326c53" /><text class="grow strong">修改密码</text><uni-icons aria-hidden="true" type="right" size="14" color="#6e8578" /></button>
        <button role="button" v-if="wechat && auth.user?.role === 'driver'" class="row profile-row" @click="openPage('common/form', { kind: 'wechat' })"><uni-icons aria-hidden="true" type="weixin" size="19" color="#326c53" /><text class="grow strong">{{ auth.user.wechat_bound ? '解绑微信' : '绑定微信' }}</text><uni-icons aria-hidden="true" type="right" size="14" color="#6e8578" /></button>
      </view>
      <button role="button" class="btn outline danger" :disabled="busy" @click="logout">退出登录</button>
    </view>
  </AppShell>
</template>
<style scoped>.profile-row { width: 100%; min-height: 50px; }</style>
