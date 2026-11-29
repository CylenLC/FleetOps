import { defineStore } from 'pinia'
import { api, cachedUser, clearSession, replaceUser, setSession } from '../api/http'
import { goHome, type Role, type User } from '../utils/domain'

type Session = { access_token: string; user: User }
export const useAuth = defineStore('auth', {
  state: () => ({ user: cachedUser() }),
  actions: {
    async login(username: string, password: string) {
      this.accept(await api<Session>('/auth/login', 'POST', { username, password }))
    },
    async loginWechat() {
      this.accept(await api<Session>('/auth/wechat', 'POST', { code: await wechatCode() }))
    },
    accept(result: Session) {
      setSession(result.access_token, result.user)
      this.user = result.user
      goHome(result.user.role)
    },
    async refresh() {
      const user = await api<User>('/users/me')
      this.user = user
      replaceUser(user)
    },
    clear() {
      this.user = null
      clearSession()
      uni.reLaunch({ url: '/pages/common/login' })
    },
  },
})
export function requireRole(role?: Role) {
  const store = useAuth()
  store.user = cachedUser()
  if (!store.user) {
    uni.reLaunch({ url: '/pages/common/login' })
    return false
  }
  if (role && store.user.role !== role) {
    goHome(store.user.role)
    return false
  }
  return true
}
export function wechatCode(): Promise<string> {
  return new Promise((resolve, reject) => {
    uni.login({
      provider: 'weixin',
      success(event) { event.code ? resolve(event.code) : reject(new Error('微信未返回登录凭证')) },
      fail() { reject(new Error('无法获取微信登录凭证')) },
    })
  })
}
