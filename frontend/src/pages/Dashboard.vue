<template>
  <div class="page dashboard-page">
    <div class="page-header">
      <div class="header-left">
        <div class="page-badge">
          <el-icon><DataAnalysis /></el-icon>
        </div>
        <div>
          <h2>数据看板</h2>
          <p class="subtitle">平台数据总览与标注进度统计</p>
        </div>
      </div>
      <div class="header-actions">
        <el-tag effect="plain" round>实时数据</el-tag>
      </div>
    </div>

    <div class="stat-grid">
      <div class="stat-card">
        <div class="stat-icon stat-icon-blue">
          <el-icon><Document /></el-icon>
        </div>
        <div class="stat-body">
          <span class="stat-label">总数据量</span>
          <span class="stat-value">{{ summary.total_source_data }}</span>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon stat-icon-green">
          <el-icon><CircleCheck /></el-icon>
        </div>
        <div class="stat-body">
          <span class="stat-label">已标注</span>
          <span class="stat-value">{{ summary.total_annotated }}</span>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon stat-icon-cyan">
          <el-icon><EditPen /></el-icon>
        </div>
        <div class="stat-body">
          <span class="stat-label">标注中</span>
          <span class="stat-value">{{ summary.annotating_count }}</span>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon stat-icon-orange">
          <el-icon><Clock /></el-icon>
        </div>
        <div class="stat-body">
          <span class="stat-label">待标注</span>
          <span class="stat-value">{{ summary.pending_count }}</span>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon stat-icon-purple">
          <el-icon><TrendCharts /></el-icon>
        </div>
        <div class="stat-body">
          <span class="stat-label">标注完成率</span>
          <span class="stat-value">{{ summary.annotation_rate }}<small>%</small></span>
        </div>
      </div>
    </div>

    <div class="panel">
      <h3 class="panel-title">用户标注统计</h3>
      <el-table :data="statistics" stripe>
        <el-table-column prop="username" label="用户名" min-width="120" />
        <el-table-column prop="real_name" label="真实姓名" min-width="120" />
        <el-table-column prop="total_annotated" label="标注总数" width="110" />
        <el-table-column prop="passed" label="通过" width="100" />
        <el-table-column prop="rejected" label="不通过" width="100" />
        <el-table-column prop="revised_passed" label="修改后通过" width="120" />
      </el-table>
    </div>

    <div class="chart-grid">
      <div class="panel chart-panel">
        <h3 class="panel-title">通过统计</h3>
        <div id="passedChart" class="chart"></div>
      </div>
      <div class="panel chart-panel">
        <h3 class="panel-title">不通过统计</h3>
        <div id="rejectedChart" class="chart"></div>
      </div>
      <div class="panel chart-panel">
        <h3 class="panel-title">修改后通过统计</h3>
        <div id="revisedChart" class="chart"></div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '@/services/api'
import { DashboardSummary, UserStatistics } from '@/types'
import {
  DataAnalysis,
  Document,
  CircleCheck,
  Clock,
  TrendCharts,
  EditPen,
} from '@element-plus/icons-vue'
import * as echarts from 'echarts'

const summary = ref<DashboardSummary>({
  total_source_data: 0,
  total_annotated: 0,
  pending_count: 0,
  annotating_count: 0,
  annotation_rate: 0,
})

const statistics = ref<UserStatistics[]>([])

onMounted(async () => {
  await loadDashboard()
})

const loadDashboard = async () => {
  try {
    const summaryData: any = await api.get('/api/dashboard/summary')
    summary.value = summaryData

    const statsData: any = await api.get('/api/dashboard/user-statistics')
    statistics.value = statsData.statistics

    const chartData: any = await api.get('/api/dashboard/chart-data')
    renderCharts(chartData)
  } catch (error) {
    console.error('Failed to load dashboard:', error)
  }
}

const renderCharts = (chartData: any) => {
  renderChart('passedChart', chartData.passed_data, '#2563eb')
  renderChart('rejectedChart', chartData.rejected_data, '#f97316')
  renderChart('revisedChart', chartData.revised_data, '#8b5cf6')
}

const renderChart = (elementId: string, data: any, color: string) => {
  const chartDom = document.getElementById(elementId)
  if (!chartDom) return

  const myChart = echarts.init(chartDom)
  const option = {
    tooltip: {},
    grid: { left: 40, right: 20, top: 30, bottom: 30 },
    xAxis: {
      data: data.categories,
      axisLine: { lineStyle: { color: '#cbd5e1' } },
      axisLabel: { color: '#64748b' },
    },
    yAxis: {
      axisLabel: { color: '#64748b' },
      splitLine: { lineStyle: { color: '#eef2f8' } },
    },
    series: [
      {
        data: data.values,
        type: 'bar',
        barWidth: 26,
        itemStyle: {
          borderRadius: [6, 6, 0, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color },
            { offset: 1, color: color + '55' },
          ]),
        },
      },
    ],
  }
  myChart.setOption(option)
}
</script>

<style scoped>
.stat-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 18px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 22px;
  background: #fff;
  border: 1px solid var(--border-soft);
  border-radius: var(--card-radius);
  box-shadow: var(--card-shadow);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.stat-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 14px 32px rgba(15, 42, 92, 0.12);
}

.stat-icon {
  width: 52px;
  height: 52px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 24px;
  flex-shrink: 0;
}

.stat-icon-blue {
  background: linear-gradient(135deg, #3b82f6, #1d4ed8);
  box-shadow: 0 8px 18px rgba(37, 99, 235, 0.3);
}

.stat-icon-green {
  background: linear-gradient(135deg, #34d399, #059669);
  box-shadow: 0 8px 18px rgba(16, 185, 129, 0.3);
}

.stat-icon-orange {
  background: linear-gradient(135deg, #fbbf24, #f97316);
  box-shadow: 0 8px 18px rgba(249, 115, 22, 0.3);
}

.stat-icon-purple {
  background: linear-gradient(135deg, #a78bfa, #7c3aed);
  box-shadow: 0 8px 18px rgba(124, 58, 237, 0.3);
}

.stat-icon-cyan {
  background: linear-gradient(135deg, #22d3ee, #0891b2);
  box-shadow: 0 8px 18px rgba(8, 145, 178, 0.3);
}

.stat-body {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
}

.stat-value {
  font-size: 27px;
  font-weight: 700;
  color: #0f2a5c;
  line-height: 1.1;
}

.stat-value small {
  font-size: 14px;
  font-weight: 500;
  margin-left: 2px;
}

.chart-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
}

.chart-panel {
  min-height: 340px;
}

.chart {
  height: 280px;
  width: 100%;
}

@media (max-width: 1400px) {
  .stat-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 1200px) {
  .chart-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 900px) {
  .stat-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
