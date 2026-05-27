<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getFiles, deleteFile } from '../api/files'
import { ElMessageBox } from 'element-plus'
import FileStatusTag from '../components/FileStatusTag.vue'

const files = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const filterStatus = ref('')
const loading = ref(false)

const fetchFiles = async () => {
  loading.value = true
  try {
    const params: Record<string, any> = { page: page.value, page_size: pageSize.value }
    if (filterStatus.value) params.status = filterStatus.value
    const res = await getFiles(params)
    files.value = res.data.items
    total.value = res.data.total
  } finally { loading.value = false }
}

const handleDelete = async (id: string) => {
  await ElMessageBox.confirm('确定删除该文件？', '确认', { type: 'warning' })
  await deleteFile(id)
  await fetchFiles()
}

const handlePageChange = (p: number) => { page.value = p; fetchFiles() }

onMounted(fetchFiles)
</script>

<template>
  <el-card>
    <el-row :gutter="16" style="margin-bottom: 16px">
      <el-col :span="6">
        <el-select v-model="filterStatus" @change="fetchFiles" placeholder="状态筛选" clearable>
          <el-option label="通过" value="passed" />
          <el-option label="可疑" value="flagged" />
          <el-option label="拒绝" value="rejected" />
          <el-option label="待审核" value="pending" />
        </el-select>
      </el-col>
    </el-row>
    <el-table :data="files" stripe v-loading="loading">
      <el-table-column prop="filename" label="文件名" />
      <el-table-column prop="file_type" label="类型" width="80" />
      <el-table-column label="大小" width="100">
        <template #default="{ row }">{{ (row.file_size / 1024).toFixed(1) }} KB</template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }"><FileStatusTag :status="row.status" /></template>
      </el-table-column>
      <el-table-column prop="created_at" label="上传时间" width="180">
        <template #default="{ row }">{{ new Date(row.created_at).toLocaleString('zh-CN') }}</template>
      </el-table-column>
      <el-table-column label="操作" width="100">
        <template #default="{ row }">
          <el-button type="danger" text @click="handleDelete(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination
      style="margin-top: 16px; justify-content: flex-end"
      :current-page="page" :page-size="pageSize" :total="total"
      @current-change="handlePageChange" layout="total, prev, pager, next"
    />
  </el-card>
</template>
