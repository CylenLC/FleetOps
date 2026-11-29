<script setup lang="ts">
import { ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { cachedUser } from '../../api/http'
import { useAuth } from '../../stores/auth'
import { errorMessage, goHome } from '../../utils/domain'
const auth = useAuth()
const username = ref('')
const password = ref('')
const busy = ref(false)
const error = ref('')
let wechat = false
// #ifdef MP-WEIXIN
wechat = true
// #endif
onLoad(() => {
  const user = cachedUser()
  if (user) goHome(user.role)
})
async function login(useWechat = false) {
  if (busy.value) return
  if (!useWechat && (!username.value.trim() || !password.value)) {
    error.value = '请输入账号和密码'
    return
  }
  error.value = ''
  busy.value = true
  try {
    if (useWechat) await auth.loginWechat()
    else await auth.login(username.value, password.value)
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <view class="login-page">
    <view class="login-frame">
      <view class="login-hero">
        <view class="login-mark"><uni-icons aria-hidden="true" type="flag-filled" size="28" color="#164e3a" /></view>
        <text class="wordmark">FleetOps</text>
        <view class="login-heading">智慧车队</view>
        <view class="login-caption">车辆运营与收支管理</view>
      </view>
      <view class="card login-card stack">
        <view class="title">登录工作台</view>
        <label class="field">
          <text class="field-label">账号</text>
          <input v-model="username" aria-label="账号" class="field-input" placeholder="请输入登录账号" maxlength="64" />
        </label>
        <label class="field">
          <text class="field-label">密码</text>
          <input v-model="password" aria-label="密码" password class="field-input" placeholder="请输入密码" maxlength="128" confirm-type="go" @confirm="login()" />
        </label>
        <view v-if="error" class="inline-error">{{ error }}</view>
        <button role="button" class="btn primary" :disabled="busy" @click="login()">{{ busy ? '正在登录…' : '登录' }}</button>
        <button role="button" v-if="wechat" class="btn outline" :disabled="busy" @click="login(true)">使用微信登录</button>
      </view>
    </view>
  </view>
</template>

<style scoped>
.login-page { min-height: 100vh; background: #ebf1ec; display: flex; justify-content: center; align-items: center; padding: 28px 18px; }
.login-frame { width: 100%; max-width: 420px; }
.login-hero { background: #124936; color: #fff; min-height: 200px; border-radius: 23px 23px 0 0; padding: 24px 24px 39px; }
.login-mark { background: #daeddf; width: 49px; height: 49px; border-radius: 14px; display: flex; align-items: center; justify-content: center; margin-bottom: 12px; }
.wordmark { font-size: 12px; color: #b8d9c5; font-weight: 700; letter-spacing: 1.7px; }
.login-heading { font-size: 35px; line-height: 1.14; font-weight: 850; margin-top: 4px; }
.login-caption { font-size: 13px; margin-top: 7px; color: #c3dfce; }
.login-card { border-radius: 19px; margin-top: -13px; padding: 23px; gap: 15px; }
</style>
