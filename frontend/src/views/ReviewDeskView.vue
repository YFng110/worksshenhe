<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getReviewQueue, submitReview } from '../api/reviews'
import { ElMessage } from 'element-plus'

const queue = ref<any[]>([])
const selected = ref<any | null>(null)
const comment = ref('')
const loading = ref(false)

const fetchQueue = async () => {
  try {
    const res = await getReviewQueue({ page: 1, page_size: 50 })
    queue.value = res.data.items
    if (!selected.value && queue.value.length) selected.value = queue.value[0]
  } catch {}
}

const handleSelect = (item: any) => { selected.value = item; comment.value = '' }

const handleVerdict = async (verdict: 'passed' | 'rejected') => {
  if (!selected.value) return
  loading.value = true
  try {
    await submitReview(selected.value.id, verdict, comment.value)
    ElMessage.success(`已${verdict === 'passed' ? '通过' : '拒绝'}`)
    queue.value = queue.value.filter((f) => f.id !== selected.value.id)
    selected.value = queue.value[0] || null
    comment.value = ''
  } finally { loading.value = false }
}

onMounted(fetchQueue)
</script>

<template>
  <el-container style="height: calc(100vh - 120px)">
    <el-aside width="300px" style="border-right: 1px solid #e4e7ed; overflow-y: auto">
      <div v-if="!queue.length" style="padding: 20px; text-align: center; color: #909399">暂无可疑文件</div>
      <div v-for="item in queue" :key="item.id"
        :class="['queue-item', { active: selected?.id === item.id }]" @click="handleSelect(item)">
        <div class="filename">{{ item.filename }}</div>
        <div class="meta">{{ item.file_type }} · {{ new Date(item.created_at).toLocaleString('zh-CN') }}</div>
      </div>
    </el-aside>
    <el-main v-if="selected" style="display: flex; flex-direction: column">
      <div style="flex: 1; overflow-y: auto">
        <h3>{{ selected.filename }}</h3>
        <p v-if="selected.file_type === 'text'"
           style="white-space: pre-wrap; background: #f5f7fa; padding: 16px; border-radius: 4px;">
          {{ selected.content_text }}
        </p>
        <p v-else style="color: #909399">图片文件（预览功能待实现）</p>
      </div>
      <div style="padding: 16px 0; border-top: 1px solid #e4e7ed">
        <el-input v-model="comment" placeholder="审核备注（可选）" type="textarea" :rows="2" />
        <div style="margin-top: 12px; display: flex; gap: 12px">
          <el-button type="success" :loading="loading" @click="handleVerdict('passed')">通过</el-button>
          <el-button type="danger" :loading="loading" @click="handleVerdict('rejected')">拒绝</el-button>
        </div>
      </div>
    </el-main>
    <el-main v-else style="display: flex; align-items: center; justify-content: center; color: #909399">
      选择一个文件开始审核
    </el-main>
  </el-container>
</template>

<style scoped>
.queue-item { padding: 12px 16px; cursor: pointer; border-bottom: 1px solid #f0f0f0; }
.queue-item:hover { background: #f5f7fa; }
.queue-item.active { background: #ecf5ff; border-left: 3px solid #409EFF; }
.filename { font-weight: 500; }
.meta { font-size: 12px; color: #909399; margin-top: 4px; }
</style>
