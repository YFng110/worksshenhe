<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ status: string }>()

const typeMap: Record<string, string> = {
  pending: 'info', processing: '', passed: 'success', flagged: 'warning', rejected: 'danger',
}
const labelMap: Record<string, string> = {
  pending: '待审核', processing: '审核中', passed: '通过', flagged: '可疑', rejected: '拒绝',
}

const tagType = computed(() => typeMap[props.status] || 'info')

const label = computed(() => labelMap[props.status] || props.status)
</script>

<template>
  <el-tag :type="tagType">{{ label }}</el-tag>
</template>
