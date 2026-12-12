<template>
  <div class="page scanner-page">
    <div class="page-header">
      <div class="header-left">
        <div class="page-badge">
          <el-icon><Search /></el-icon>
        </div>
        <div>
          <h2>数据扫描管理</h2>
          <p class="subtitle">扫描数据目录、上传数据文件并查看导入结果</p>
        </div>
      </div>
      <div class="header-actions">
        <el-button @click="triggerUploadJson">
          <el-icon><UploadFilled /></el-icon>
          上传 JSON
        </el-button>
        <el-button type="primary" @click="handleScan" :loading="scanning">
          <el-icon><Refresh /></el-icon>
          {{ scanning ? '扫描中...' : '立即扫描' }}
        </el-button>
        <input ref="jsonInputRef" type="file" accept=".json,application/json" class="hidden-input" @change="handleJsonUpload" />
        <input ref="pdfInputRef" type="file" accept=".pdf,application/pdf" class="hidden-input" @change="handlePdfUpload" />
      </div>
    </div>

    <div class="stat-grid">
      <div class="stat-card">
        <div class="stat-icon stat-icon-orange">
          <el-icon><Clock /></el-icon>
        </div>
        <div class="stat-body">
          <span class="stat-label">待标注数据</span>
          <span class="stat-value">{{ pendingCount }}</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon stat-icon-cyan">
          <el-icon><EditPen /></el-icon>
        </div>
        <div class="stat-body">
          <span class="stat-label">标注中数据</span>
          <span class="stat-value">{{ annotatingCount }}</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon stat-icon-green">
          <el-icon><CircleCheck /></el-icon>
        </div>
        <div class="stat-body">
          <span class="stat-label">已标注数据</span>
          <span class="stat-value">{{ annotatedCount }}</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon stat-icon-blue">
          <el-icon><Files /></el-icon>
        </div>
        <div class="stat-body">
          <span class="stat-label">总数据量</span>
          <span class="stat-value">{{ totalCount }}</span>
        </div>
      </div>
    </div>

    <div v-if="scanMessage" :class="['scan-message', scanMessage.type]">
      <el-icon v-if="scanMessage.type === 'success'"><CircleCheck /></el-icon>
      <el-icon v-else><WarningFilled /></el-icon>
      <span>{{ scanMessage.text }}</span>
    </div>

    <div class="panel">
      <el-table :data="sourceDataList" stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="filename" label="文件名" min-width="160" show-overflow-tooltip />
        <el-table-column prop="title" label="标题" min-width="260" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" effect="light" round>
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleViewDetail(row)">详情</el-button>
            <el-button link type="success" @click="triggerUploadPdf(row.id)">上传PDF</el-button>
            <el-button link type="danger" @click="handleDelete(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        :page-size="pageSize"
        :total="totalSourceData"
        layout="total, prev, pager, next"
        @current-change="loadSourceData"
        class="pagination"
      />
    </div>

    <el-dialog v-model="detailDialogVisible" title="数据详情" width="560px">
      <el-descriptions :column="1" border v-if="selectedData">
        <el-descriptions-item label="数据 ID">{{ selectedData.id }}</el-descriptions-item>
        <el-descriptions-item label="文件名">{{ selectedData.filename }}</el-descriptions-item>
        <el-descriptions-item label="标题">{{ selectedData.title }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(selectedData.status)" effect="light" round>
            {{ getStatusText(selectedData.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ selectedData.created_at }}</el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/services/api'
import {
  Search,
  UploadFilled,
  Refresh,
  Clock,
  CircleCheck,
  Files,
  WarningFilled,
  EditPen,
} from '@element-plus/icons-vue'

interface SourceRow {
  id: number
  filename: string
  title: string
  status: string
  created_at: string
}

const scanning = ref(false)
const loading = ref(false)
const scanMessage = ref<{ type: 'success' | 'error'; text: string } | null>(null)

const sourceDataList = ref<SourceRow[]>([])
const totalSourceData = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

const pendingCount = ref(0)
const annotatingCount = ref(0)
const annotatedCount = ref(0)
const totalCount = ref(0)

const detailDialogVisible = ref(false)
const selectedData = ref<SourceRow | null>(null)

const jsonInputRef = ref<HTMLInputElement | null>(null)
const pdfInputRef = ref<HTMLInputElement | null>(null)
const pdfTargetId = ref<number | null>(null)

onMounted(async () => {
  await loadSourceData()
  await loadStatistics()
})

const loadStatistics = async () => {
  try {
    const response: any = await api.get('/api/dashboard/summary')
    pendingCount.value = response.pending_count || 0
    annotatingCount.value = response.annotating_count || 0
    annotatedCount.value = response.total_annotated || 0
    totalCount.value = response.total_source_data || 0
  } catch (error) {
    console.error('Failed to load statistics:', error)
  }
}

const loadSourceData = async () => {
  loading.value = true
  try {
    const skip = (currentPage.value - 1) * pageSize.value
    const response: any = await api.get('/api/scanner/list', {
      params: { skip, limit: pageSize.value },
    })
    sourceDataList.value = response.data || []
    totalSourceData.value = response.total || 0
  } catch (error) {
    ElMessage.error('加载源数据失败')
  } finally {
    loading.value = false
  }
}

const handleScan = async () => {
  scanning.value = true
  scanMessage.value = null

  try {
    const response: any = await api.post('/api/scanner/scan')
    const count = response.count || 0

    scanMessage.value = {
      type: 'success',
      text: `扫描完成！新增 ${count} 条数据`,
    }

    await loadStatistics()
    await loadSourceData()
    ElMessage.success('扫描完成')
  } catch (error: any) {
    scanMessage.value = {
      type: 'error',
      text: error.response?.data?.detail || '扫描失败',
    }
    ElMessage.error('扫描失败')
  } finally {
    scanning.value = false
  }
}

const triggerUploadJson = () => {
  jsonInputRef.value?.click()
}

const handleJsonUpload = async (event: Event) => {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return

  const formData = new FormData()
  formData.append('file', file)

  try {
    const response: any = await api.post('/api/file/upload-json', formData)
    ElMessage.success(`上传成功：${response.title || response.filename}`)
    await loadStatistics()
    await loadSourceData()
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '上传失败')
  }
}

const triggerUploadPdf = (id: number) => {
  pdfTargetId.value = id
  pdfInputRef.value?.click()
}

const handlePdfUpload = async (event: Event) => {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  const targetId = pdfTargetId.value
  if (!file || !targetId) return

  const formData = new FormData()
  formData.append('file', file)

  try {
    await api.post(`/api/file/upload-pdf/${targetId}`, formData)
    ElMessage.success('PDF上传成功')
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || 'PDF上传失败')
  } finally {
    pdfTargetId.value = null
  }
}

const handleViewDetail = (row: SourceRow) => {
  selectedData.value = row
  detailDialogVisible.value = true
}

const handleDelete = async (id: number) => {
  try {
    await ElMessageBox.confirm(
      '确定要删除这条数据吗？此操作不可恢复。',
      '删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await api.delete(`/api/scanner/delete/${id}`)
    ElMessage.success('删除成功')
    await loadSourceData()
    await loadStatistics()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.response?.data?.detail || '删除失败')
    }
  }
}

const getStatusType = (status: string) => {
  const typeMap: Record<string, string> = {
    pending: 'warning',
    annotating: 'primary',
    annotated: 'success',
    approved: 'success',
  }
  return typeMap[status] || 'info'
}

const getStatusText = (status: string) => {
  const textMap: Record<string, string> = {
    pending: '待标注',
    annotating: '标注中',
    annotated: '已标注',
    approved: '已通过',
  }
  return textMap[status] || status
}
</script>

<style scoped>
.hidden-input {
  display: none;
}

.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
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

.scan-message {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 18px;
  border-radius: 12px;
  font-size: 14px;
}

.scan-message.success {
  background: #ecfdf5;
  color: #059669;
  border: 1px solid #a7f3d0;
}

.scan-message.error {
  background: #fef2f2;
  color: #dc2626;
  border: 1px solid #fecaca;
}

.pagination {
  margin-top: 18px;
}
</style>
