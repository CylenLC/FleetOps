import type { User } from '../utils/domain'

let base = import.meta.env.VITE_API_BASE || ''
// #ifdef MP-WEIXIN
base = base || 'http://127.0.0.1:8000'
// #endif
const prefix = base.replace(/\/$/, '') + '/api/v1'
const tokenKey = 'fleetops.token'
const profileKey = 'fleetops.user'
let redirecting = false

export function cachedUser(): User | null {
  return uni.getStorageSync(profileKey) || null
}
export function setSession(token: string, user: User) {
  uni.setStorageSync(tokenKey, token)
  uni.setStorageSync(profileKey, user)
}
export function replaceUser(user: User) { uni.setStorageSync(profileKey, user) }
export function clearSession() {
  uni.removeStorageSync(tokenKey)
  uni.removeStorageSync(profileKey)
}
function authHeaders(): Record<string, string> {
  const token = uni.getStorageSync(tokenKey)
  return token ? { Authorization: 'Bearer ' + token } : {}
}
export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) { super(message) }
}
function responseError(status: number, data: any) {
  const error = data?.error
  const first = error?.fields?.[0]
  return new ApiError(status, error?.code || 'request_failed',
    first ? error.message + ' · ' + first.path.replace(/^body\./, '') + ' ' + first.message
      : error?.message || '请求失败（' + status + '）')
}
function expired(status: number, path: string) {
  if (status !== 401 || ['/auth/login', '/auth/wechat'].includes(path)) return
  clearSession()
  if (!redirecting) {
    redirecting = true
    uni.reLaunch({ url: '/pages/common/login', complete: () => { redirecting = false } })
  }
}
type Method = 'GET' | 'POST' | 'PUT' | 'DELETE'
export function api<T = any>(path: string, method: Method = 'GET', data?: any, key?: string): Promise<T> {
  return new Promise((resolve, reject) => {
    uni.request({
      url: prefix + path, method, data, timeout: 15000,
      header: { ...authHeaders(), ...(key ? { 'Idempotency-Key': key } : {}) },
      success(result) {
        if (result.statusCode >= 200 && result.statusCode < 300) resolve(result.data as T)
        else {
          expired(result.statusCode, path)
          reject(responseError(result.statusCode, result.data))
        }
      },
      fail() { reject(new Error('无法连接服务，请检查网络后重试')) },
    })
  })
}
export function upload(kind: string, filePath: string, progress: (percent: number) => void): Promise<any> {
  return new Promise((resolve, reject) => {
    const task = uni.uploadFile({
      url: prefix + '/attachments/' + kind, filePath, name: 'file', header: authHeaders(), timeout: 30000,
      success(result) {
        let data: any
        try { data = JSON.parse(result.data) } catch { data = {} }
        if (result.statusCode === 201) resolve(data)
        else {
          expired(result.statusCode, '/attachments/' + kind)
          reject(responseError(result.statusCode, data))
        }
      },
      fail() { reject(new Error('图片上传失败，请重试')) },
    })
    task.onProgressUpdate(event => progress(event.progress))
  })
}
export function download(id: string): Promise<string> {
  return new Promise((resolve, reject) => {
    uni.downloadFile({
      url: prefix + '/attachments/' + encodeURIComponent(id), header: authHeaders(), timeout: 15000,
      success(result) {
        if (result.statusCode === 200) resolve(result.tempFilePath)
        else {
          expired(result.statusCode, '/attachments')
          reject(responseError(result.statusCode, null))
        }
      },
      fail() { reject(new Error('凭证加载失败，请重试')) },
    })
  })
}
