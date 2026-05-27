<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Upload } from '@element-plus/icons-vue'
import { uploadFile, getFileDetail } from '../api/files'

interface UploadItem {
  uid: string
  name: string
  status: 'uploading' | 'uploaded' | 'error'
  fileId?: string
  moderationStatus?: string
  errorMsg?: string
}

const uploadItems = ref<UploadItem[]>([])

const handleUpload = async (options: any) => {
  const item: UploadItem = { uid: Date.now().toString(), name: options.file.name, status: 'uploading' }
  uploadItems.value.unshift(item)
  try {
    const res = await uploadFile(options.file)
    item.fileId = res.data.id
    item.status = 'uploaded'
    item.moderationStatus = 'pending'
    ElMessage.success(`${options.file.name} 上传成功，审核中...`)
    pollModerationStatus(item)
  } catch {
    item.status = 'error'
    item.errorMsg = '上传失败'
  }
}

const pollModerationStatus = (item: UploadItem) => {
  const timer = setInterval(async () => {
    if (!item.fileId) return
    try {
      const res = await getFileDetail(item.fileId)
      item.moderationStatus = res.data.status
      if (['passed', 'flagged', 'rejected'].includes(res.data.status)) clearInterval(timer)
    } catch { clearInterval(timer) }
  }, 2000)
}

const statusLabel: Record<string, string> = {
  pending: '待审核', processing: '审核中', passed: '通过', flagged: '可疑', rejected: '拒绝',
}
const statusColor: Record<string, string> = {
  pending: '#909399', processing: '#409EFF', passed: '#67C23A', flagged: '#E6A23C', rejected: '#F56C6C',
}
</script>

<template>
  <div>
    <el-card>
      <el-upload drag multiple :http-request="handleUpload" :show-file-list="false"
        accept=".txt,.md,.csv,.json,.png,.jpg,.jpeg,.gif,.bmp,.webp">
        <el-icon style="font-size: 48px"><Upload /></el-icon>
        <div>拖拽文件到此处或点击上传</div>
        <template #tip>
          <div style="margin-top: 8px; color: #909399">
            支持 .txt .md .csv .json .png .jpg .jpeg .gif .bmp .webp，单文件最大 50MB
          </div>
        </template>
      </el-upload>
    </el-card>

    <el-card style="margin-top: 16px" v-if="uploadItems.length">
      <template #header>上传记录</template>
      <el-table :data="uploadItems" stripe>
        <el-table-column prop="name" label="文件名" />
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag v-if="row.status === 'uploading'" type="info">上传中</el-tag>
            <el-tag v-else-if="row.status === 'error'" type="danger">{{ row.errorMsg }}</el-tag>
            <el-tag v-else :color="statusColor[row.moderationStatus || 'pending']" effect="dark">
              {{ statusLabel[row.moderationStatus || 'pending'] }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>
