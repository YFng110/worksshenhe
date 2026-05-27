<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { getOverview, getTrends } from '../api/stats'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { PieChart, LineChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, LegendComponent, GridComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([PieChart, LineChart, TitleComponent, TooltipComponent, LegendComponent, GridComponent, CanvasRenderer])

const overview = ref({ today_total: 0, passed: 0, flagged: 0, rejected: 0, pending: 0 })
const trendDays = ref<{ date: string; total: number; passed: number; flagged: number; rejected: number }[]>([])

onMounted(async () => {
  try {
    const [ov, tr] = await Promise.all([getOverview(), getTrends(7)])
    overview.value = ov.data
    trendDays.value = tr.data.days
  } catch {}
})

const pieOption = computed(() => ({
  tooltip: { trigger: 'item' },
  legend: { bottom: 0 },
  series: [{
    type: 'pie', radius: ['40%', '70%'],
    data: [
      { name: '通过', value: overview.value.passed, itemStyle: { color: '#67C23A' } },
      { name: '可疑', value: overview.value.flagged, itemStyle: { color: '#E6A23C' } },
      { name: '拒绝', value: overview.value.rejected, itemStyle: { color: '#F56C6C' } },
      { name: '待处理', value: overview.value.pending, itemStyle: { color: '#909399' } },
    ],
  }],
}))

const lineOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  legend: { data: ['通过', '可疑', '拒绝'] },
  xAxis: { type: 'category', data: trendDays.value.map((d) => d.date) },
  yAxis: { type: 'value' },
  series: [
    { name: '通过', type: 'line', data: trendDays.value.map((d) => d.passed), color: '#67C23A' },
    { name: '可疑', type: 'line', data: trendDays.value.map((d) => d.flagged), color: '#E6A23C' },
    { name: '拒绝', type: 'line', data: trendDays.value.map((d) => d.rejected), color: '#F56C6C' },
  ],
}))
</script>

<template>
  <div>
    <el-row :gutter="16">
      <el-col :span="6" v-for="item in [
        { label: '今日处理', value: overview.today_total, color: '#409EFF' },
        { label: '通过', value: overview.passed, color: '#67C23A' },
        { label: '可疑', value: overview.flagged, color: '#E6A23C' },
        { label: '拒绝', value: overview.rejected, color: '#F56C6C' },
      ]" :key="item.label">
        <el-card>
          <div class="stat-card">
            <div class="stat-value" :style="{ color: item.color }">{{ item.value }}</div>
            <div class="stat-label">{{ item.label }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="12">
        <el-card><VChart :option="pieOption" style="height: 300px" /></el-card>
      </el-col>
      <el-col :span="12">
        <el-card><VChart :option="lineOption" style="height: 300px" /></el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.stat-card { text-align: center; padding: 12px 0; }
.stat-value { font-size: 32px; font-weight: bold; }
.stat-label { font-size: 14px; color: #909399; margin-top: 4px; }
</style>
