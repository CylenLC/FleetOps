<script setup lang="ts">
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { api, download, upload } from '../api/http'
import { errorMessage, opKey } from '../utils/domain'

interface FileEntry {
  key: string
  id?: string
  path?: string
  progress?: number
  error?: string
  linked?: boolean
}
const props = defineProps<{ ids: string[]; kind?: 'expenses' | 'incomes'; editable?: boolean; cameraFirst?: boolean }>()
const emit = defineEmits<{ 'update:ids': [string[]]; busy: [boolean]; failed: [boolean] }>()
const files = ref<FileEntry[]>([])
const error = ref('')
let mounted = true
onBeforeUnmount(() => { mounted = false })
watch(() => props.ids, (ids) => {
  const present = new Set(files.value.map(item => item.id))
  for (const id of ids) {
    if (present.has(id)) continue
    const row = reactive<FileEntry>({ key: id, id, linked: true })
    files.value.push(row)
    void download(id).then(path => { row.path = path }).catch(() => { row.error = '凭证加载失败' })
  }
}, { immediate: true })
const active = computed(() => files.value.some(item => item.progress !== undefined && !item.error && !item.id))
watch(active, value => emit('busy', value), { flush: 'sync' })
const failed = computed(() => files.value.some(item => !item.id && Boolean(item.error)))
watch(failed, value => emit('failed', value), { flush: 'sync' })
function update() { emit('update:ids', files.value.flatMap(item => item.id ? [item.id] : [])) }
async function send(item: FileEntry) {
  if (!item.path || !props.kind) return
  item.error = ''
  item.progress = 0
  try {
    const result = await upload(props.kind, item.path, value => { item.progress = value })
    item.id = result.id
    if (mounted) update()
  } catch (e) { item.error = errorMessage(e) }
  finally { delete item.progress }
}
function choose(source: 'camera' | 'album') {
  if (files.value.length >= 9) return
  error.value = ''
  uni.chooseImage({
    count: source === 'camera' ? 1 : 9 - files.value.length,
    sizeType: ['compressed'], sourceType: [source],
    success(result) {
      const paths = typeof result.tempFilePaths === 'string' ? [result.tempFilePaths] : result.tempFilePaths
      for (const path of paths.slice(0, 9 - files.value.length)) {
        const item = reactive<FileEntry>({ key: opKey(), path, progress: 0 })
        files.value.push(item)
        void send(item)
      }
    },
    fail(result) { if (!result.errMsg.includes('cancel')) error.value = '无法打开相机或相册，请检查权限' },
  })
}
async function remove(item: FileEntry) {
  if (item.progress !== undefined) return
  error.value = ''
  try {
    if (item.id && !item.linked) await api('/attachments/' + item.id, 'DELETE')
    files.value = files.value.filter(record => record.key !== item.key)
    update()
  } catch (e) { error.value = errorMessage(e) }
}
async function preview(item: FileEntry) {
  try {
    if (!item.path && item.id) item.path = await download(item.id)
    if (!item.path) return
    item.error = ''
    const urls = files.value.flatMap(record => record.path ? [record.path] : [])
    uni.previewImage({ current: item.path, urls })
  } catch (e) { item.error = errorMessage(e) }
}
</script>
<template>
  <view class="stack">
    <view v-if="editable" class="grid-two">
      <button role="button" class="btn" :class="{ primary: cameraFirst }" :disabled="files.length >= 9" @click="choose('camera')"><uni-icons aria-hidden="true" type="camera" size="20" :color="cameraFirst ? '#fff' : '#22694f'" />拍照</button>
      <button role="button" class="btn outline" :disabled="files.length >= 9" @click="choose('album')"><uni-icons aria-hidden="true" type="image" size="20" color="#22694f" />从相册选取</button>
    </view>
    <view v-if="editable" class="small subtle">每张最多 8 MB · {{ files.length }} / 9 张</view>
    <view v-if="files.length" :class="['images', { evidence: !editable }]">
      <view v-for="item in files" :key="item.key" class="file-item">
        <button role="button" class="thumbnail" aria-label="预览凭证" @click="preview(item)"><image v-if="item.path" :src="item.path" :mode="editable ? 'aspectFill' : 'aspectFit'" /><uni-icons aria-hidden="true" v-else type="image" size="27" color="#619077" /></button>
        <progress v-if="item.progress !== undefined" :percent="item.progress" activeColor="#287657" stroke-width="4" />
        <view v-if="item.error" class="small danger">{{ item.error }}</view>
        <view v-if="editable" class="flex wrap">
          <button role="button" v-if="item.error && !item.id" class="btn compact" @click="send(item)">重试</button>
          <button role="button" class="btn compact red" :disabled="item.progress !== undefined" @click="remove(item)">移除</button>
        </view>
      </view>
    </view>
    <view v-else-if="!editable" class="empty">没有凭证图片</view>
    <view v-if="error" class="inline-error">{{ error }}</view>
  </view>
</template>
<style scoped>
.images { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: 8px; }
.file-item { display: flex; flex-direction: column; gap: 4px; }
.thumbnail { width: 100%; height: 75px; background: #edf4ef; border-radius: 3px; overflow: hidden; display: flex; align-items: center; justify-content: center; }
.thumbnail image { width: 100%; height: 100%; }
.evidence { grid-template-columns:repeat(2,minmax(0,1fr)); }
.evidence .thumbnail { height:120px; border:1px solid var(--line); background:#eeece5; }
</style>
