<template>
  <div class="page admin-annotation-page">
    <div class="page-header">
      <div class="header-left">
        <div class="page-badge">
          <el-icon><DocumentCopy /></el-icon>
        </div>
        <div>
          <h2>标注管理</h2>
          <p class="subtitle">查看全部标注记录、审核与打回重做</p>
        </div>
      </div>
      <div class="header-actions">
        <el-input
          v-model="searchText"
          placeholder="搜索标注员或标题..."
          class="search-input"
          clearable
          @input="handleSearch"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
      </div>
    </div>

    <div class="panel">
      <el-table
        :data="annotationList"
        stripe
        v-loading="loading"
        :default-sort="{ prop: 'created_at', order: 'descending' }"
      >
        <el-table-column prop="annotator_name" label="标注员" width="110" />
        <el-table-column prop="title" label="数据标题" min-width="220" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" effect="light" round>
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="170" sortable />
        <el-table-column prop="submitted_at" label="提交时间" width="170" />
        <el-table-column label="操作" width="300" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="row.status === 'pending'"
              link
              type="success"
              @click="handleApprove(row)"
            >
              审核通过
            </el-button>
            <el-button
              v-if="row.status === 'pending'"
              link
              type="danger"
              @click="handleRejectClick(row)"
            >
              审核不通过
            </el-button>
            <el-button
              v-if="row.status === 'passed' || row.status === 'revised_passed'"
              link
              type="warning"
              @click="handleRejectClick(row)"
            >
              打回重做
            </el-button>
            <el-button link type="primary" @click="handleViewDetail(row)">查看详情</el-button>
            <el-button link type="primary" @click="handleViewPDF(row)">查看PDF</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        :page-size="pageSize"
        :total="totalAnnotations"
        layout="total, prev, pager, next"
        @current-change="loadAnnotations"
        class="pagination"
      />
    </div>

    <!-- 打回确认对话框 -->
    <el-dialog v-model="rejectDialogVisible" title="打回标注" width="500px">
      <div class="reject-dialog-content">
        <div class="info-item">
          <span class="label">标注员：</span>
          <span class="value">{{ selectedRecord?.annotator_name }}</span>
        </div>
        <div class="info-item">
          <span class="label">数据标题：</span>
          <span class="value">{{ selectedRecord?.title }}</span>
        </div>
        <div class="info-item">
          <span class="label">当前状态：</span>
          <el-tag :type="getStatusType(selectedRecord?.status)" effect="light" round>
            {{ getStatusText(selectedRecord?.status) }}
          </el-tag>
        </div>
        <div class="info-item column">
          <span class="label">打回原因：</span>
          <el-input
            v-model="rejectReason"
            type="textarea"
            placeholder="输入打回原因（可选）"
            :rows="4"
          />
        </div>
      </div>

      <template #footer>
        <el-button @click="rejectDialogVisible = false">取消</el-button>
        <el-button type="warning" @click="handleRejectConfirm">确认打回</el-button>
      </template>
    </el-dialog>

    <!-- 详情查看对话框 -->
    <el-dialog v-model="detailDialogVisible" title="标注详情" width="920px" top="5vh" destroy-on-close>
      <div v-loading="detailLoading" class="detail-body">
        <el-descriptions :column="3" border>
          <el-descriptions-item label="记录ID">{{ selectedRecord?.id }}</el-descriptions-item>
          <el-descriptions-item label="标注员">{{ detailData?.annotator_name || selectedRecord?.annotator_name }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getStatusType(detailData?.status || selectedRecord?.status)" effect="light" round>
              {{ getStatusText(detailData?.status || selectedRecord?.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="数据标题" :span="3">
            {{ detailData?.title || selectedRecord?.title }}
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ detailData?.created_at || selectedRecord?.created_at }}</el-descriptions-item>
          <el-descriptions-item label="提交时间">{{ detailData?.submitted_at || selectedRecord?.submitted_at || '-' }}</el-descriptions-item>
          <el-descriptions-item label="修改次数">{{ detailData?.revision_count ?? selectedRecord?.revision_count ?? 0 }}</el-descriptions-item>
        </el-descriptions>

        <el-tabs v-model="detailTab" class="detail-tabs">
          <el-tab-pane label="对比视图" name="compare">
            <el-table
              :data="compareRows"
              border
              size="small"
              max-height="420"
              :row-class-name="compareRowClass"
            >
              <el-table-column prop="field" label="字段" width="280" />
              <el-table-column prop="original" label="原始值" min-width="220" show-overflow-tooltip />
              <el-table-column prop="annotated" label="标注值" min-width="220" show-overflow-tooltip />
            </el-table>
          </el-tab-pane>
          <el-tab-pane label="标注数据(JSON)" name="annotated">
            <pre class="json-view">{{ formatJson(detailData?.annotated_data) }}</pre>
          </el-tab-pane>
          <el-tab-pane label="原始数据(JSON)" name="original">
            <pre class="json-view">{{ formatJson(detailData?.original_data) }}</pre>
          </el-tab-pane>
          <el-tab-pane label="修改差异" name="changes">
            <el-table v-if="changeRows.length" :data="changeRows" border size="small" max-height="420">
              <el-table-column prop="field" label="字段" width="280" />
              <el-table-column prop="change" label="修改内容" />
            </el-table>
            <el-empty v-else description="无修改记录" :image-size="80" />
          </el-tab-pane>
        </el-tabs>
      </div>

      <template #footer>
        <el-button @click="detailDialogVisible = false">关闭</el-button>
        <el-button v-if="selectedRecord?.status === 'pending'" type="danger" plain @click="handleDetailReject">
          审核不通过
        </el-button>
        <el-button v-if="selectedRecord?.status === 'pending'" type="success" @click="handleDetailApprove">
          审核通过
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { DocumentCopy, Search } from '@element-plus/icons-vue'
import api from '@/services/api'

interface AnnotationRecord {
  id: number
  annotator_id: number
  annotator_name: string
  source_data_id: number
  title: string
  status: string
  created_at: string
  submitted_at: string | null
  revision_count: number
}

const loading = ref(false)
const annotationList = ref<AnnotationRecord[]>([])
const totalAnnotations = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const searchText = ref('')

const rejectDialogVisible = ref(false)
const detailDialogVisible = ref(false)
const selectedRecord = ref<AnnotationRecord | null>(null)
const rejectReason = ref('')
const detailLoading = ref(false)
const detailData = ref<any>(null)
const detailTab = ref('compare')

const flattenData = (obj: any, prefix = ''): Record<string, any> => {
  const result: Record<string, any> = {}

  const walk = (value: any, path: string) => {
    if (value && typeof value === 'object') {
      if (Array.isArray(value)) {
        value.forEach((item, index) => walk(item, `${path}[${index}]`))
      } else {
        Object.entries(value).forEach(([key, val]) => {
          walk(val, path ? `${path}.${key}` : key)
        })
      }
    } else {
      result[path] = value
    }
  }

  walk(obj, prefix)
  return result
}

const formatCell = (value: any) => {
  if (value === null) return 'null'
  if (value === undefined) return ''
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

const compareRows = computed(() => {
  const original = flattenData(detailData.value?.original_data || {})
  const annotated = flattenData(detailData.value?.annotated_data || {})
  const keys = Array.from(new Set([...Object.keys(original), ...Object.keys(annotated)]))

  return keys.map((field) => ({
    field,
    original: formatCell(original[field]),
    annotated: formatCell(annotated[field]),
    changed: JSON.stringify(original[field]) !== JSON.stringify(annotated[field]),
  }))
})

const compareRowClass = ({ row }: { row: { changed: boolean } }) => (row.changed ? 'changed-row' : '')

const changeRows = computed(() => {
  const changes = detailData.value?.annotations
  if (!changes || typeof changes !== 'object') return []
  return Object.entries(changes).map(([field, change]) => ({
    field,
    change: String(change),
  }))
})

const formatJson = (value: any) => {
  if (value === null || value === undefined) return '暂无数据'
  try {
    return JSON.stringify(value, null, 2)
  } catch {
    return String(value)
  }
}

onMounted(() => {
  loadAnnotations()
})

const loadAnnotations = async () => {
  loading.value = true
  try {
    const skip = (currentPage.value - 1) * pageSize.value
    const params: any = { skip, limit: pageSize.value }

    if (searchText.value) {
      params.search = searchText.value
    }

    const response: any = await api.get('/api/annotation/list', { params })
    annotationList.value = response.history || []
    totalAnnotations.value = response.total || 0
  } catch (error) {
    ElMessage.error('加载标注列表失败')
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  currentPage.value = 1
  loadAnnotations()
}

const handleApprove = async (row: AnnotationRecord) => {
  try {
    await ElMessageBox.confirm(
      `确定审核通过「${row.title}」的标注吗？`,
      '审核确认',
      {
        confirmButtonText: '通过',
        cancelButtonText: '取消',
        type: 'success',
      }
    )

    await api.put(`/api/annotation/review/${row.id}`, { action: 'passed' })
    ElMessage.success('审核已通过')
    detailDialogVisible.value = false
    await loadAnnotations()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.response?.data?.detail || '审核失败')
    }
  }
}

const handleRejectClick = (row: AnnotationRecord) => {
  selectedRecord.value = row
  rejectReason.value = ''
  rejectDialogVisible.value = true
}

const handleRejectConfirm = async () => {
  if (!selectedRecord.value) return

  try {
    await ElMessageBox.confirm(
      `确定要打回“${selectedRecord.value.title}”的标注吗？标注员将需要重新标注。`,
      '打回确认',
      {
        confirmButtonText: '确认打回',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    if (selectedRecord.value.status === 'pending') {
      await api.put(`/api/annotation/review/${selectedRecord.value.id}`, { action: 'rejected' })
    } else {
      await api.put(`/api/annotation/reject/${selectedRecord.value.id}`, {
        action: 'rejected',
      })
    }

    ElMessage.success('已打回标注，标注员需要重新标注')
    rejectDialogVisible.value = false
    detailDialogVisible.value = false
    await loadAnnotations()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.response?.data?.detail || '打回失败')
    }
  }
}

const handleViewDetail = async (row: AnnotationRecord) => {
  selectedRecord.value = row
  detailData.value = null
  detailTab.value = 'compare'
  detailDialogVisible.value = true
  detailLoading.value = true

  try {
    detailData.value = await api.get(`/api/annotation/detail/${row.id}`)
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '加载标注详情失败')
  } finally {
    detailLoading.value = false
  }
}

const handleDetailApprove = () => {
  if (selectedRecord.value) {
    handleApprove(selectedRecord.value)
  }
}

const handleDetailReject = () => {
  if (selectedRecord.value) {
    handleRejectClick(selectedRecord.value)
  }
}

const handleViewPDF = async (row: AnnotationRecord) => {
  try {
    const blob: any = await api.get(`/api/annotation/pdf/${row.source_data_id}`, {
      responseType: 'blob',
    })
    const url = window.URL.createObjectURL(new Blob([blob], { type: 'application/pdf' }))
    window.open(url, '_blank')
    setTimeout(() => window.URL.revokeObjectURL(url), 60000)
  } catch (error) {
    ElMessage.error('该数据没有可查看的PDF文件')
  }
}

const getStatusType = (status?: string) => {
  const typeMap: Record<string, string> = {
    draft: 'info',
    pending: 'warning',
    passed: 'success',
    rejected: 'danger',
    revised_passed: 'success',
  }
  return typeMap[status || ''] || 'info'
}

const getStatusText = (status?: string) => {
  const textMap: Record<string, string> = {
    draft: '草稿',
    pending: '待审核',
    passed: '已通过',
    rejected: '不通过',
    revised_passed: '修改后通过',
  }
  return textMap[status || ''] || status || '-'
}
</script>

<style scoped>
.search-input {
  width: 280px;
}

.pagination {
  margin-top: 18px;
}

.reject-dialog-content {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.info-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
}

.info-item.column {
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
}

.info-item .label {
  color: var(--text-secondary);
}

.info-item .value {
  color: #1e293b;
  font-weight: 500;
}

.detail-body {
  min-height: 240px;
}

.detail-tabs {
  margin-top: 20px;
}

.json-view {
  margin: 0;
  padding: 16px 18px;
  max-height: 46vh;
  overflow: auto;
  background: #f7faff;
  border: 1px solid var(--border-soft);
  border-radius: 10px;
  font-family: Consolas, Monaco, 'Courier New', monospace;
  font-size: 12px;
  line-height: 1.7;
  color: #334155;
  white-space: pre-wrap;
  word-break: break-word;
}

:deep(.el-table .changed-row td) {
  background: #fff7ed !important;
}
</style>
