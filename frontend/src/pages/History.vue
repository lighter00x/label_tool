<template>
  <div class="page history-page">
    <div class="page-header">
      <div class="header-left">
        <div class="page-badge">
          <el-icon><DocumentCopy /></el-icon>
        </div>
        <div>
          <h2>标注历史</h2>
          <p class="subtitle">查看历史标注记录，支持二次修改与删除</p>
        </div>
      </div>
    </div>

    <div class="panel">
      <el-table :data="history" stripe>
        <el-table-column prop="title" label="标题" min-width="240" show-overflow-tooltip />
        <el-table-column v-if="isAdmin" prop="annotator_name" label="标注人" width="130" />
        <el-table-column prop="status" label="状态" width="130">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" effect="light" round>
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column prop="revision_count" label="修改次数" width="100" align="center" />
        <el-table-column label="操作" width="210" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status !== 'draft'" link type="primary" @click="handleRevise(row.record_id)">二次修改</el-button>
            <el-button
              v-if="row.status === 'draft' || row.status === 'rejected'"
              link
              type="danger"
              @click="handleDelete(row.record_id)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        :page-size="pageSize"
        :total="totalHistory"
        layout="total, prev, pager, next"
        @current-change="loadHistory"
        class="pagination"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { useAnnotationStore } from '@/stores/annotation'
import { ElMessage, ElMessageBox } from 'element-plus'
import { DocumentCopy } from '@element-plus/icons-vue'
import { AnnotationHistory } from '@/types'
import api from '@/services/api'

const router = useRouter()
const userStore = useUserStore()
const annotationStore = useAnnotationStore()

const history = ref<AnnotationHistory[]>([])
const totalHistory = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)

const isAdmin = computed(() => userStore.isAdmin)

onMounted(() => {
  loadHistory()
})

const loadHistory = async () => {
  try {
    const skip = (currentPage.value - 1) * pageSize.value
    await annotationStore.getHistory(skip, pageSize.value)
    history.value = annotationStore.history
    totalHistory.value = annotationStore.totalHistory
  } catch (error) {
    ElMessage.error('加载历史记录失败')
  }
}

const getStatusType = (status: string) => {
  const typeMap: Record<string, string> = {
    draft: 'info',
    pending: 'warning',
    passed: 'success',
    rejected: 'danger',
    revised_passed: 'success',
  }
  return typeMap[status] || 'info'
}

const getStatusText = (status: string) => {
  const textMap: Record<string, string> = {
    draft: '草稿',
    pending: '待审核',
    passed: '已通过',
    rejected: '不通过',
    revised_passed: '修改后通过',
  }
  return textMap[status] || status
}

const handleRevise = async (recordId: number) => {
  try {
    const detail: any = await annotationStore.getDetail(recordId)
    // 存储在状态中，导航到标注页面
    annotationStore.currentTask = {
      source_data_id: detail.source_data_id,
      title: detail.title,
      json_data: detail.annotated_data,
      pdf_url: detail.pdf_url,
      record_id: recordId,
    }
    annotationStore.currentData = JSON.parse(JSON.stringify(detail.annotated_data))
    annotationStore.recordId = recordId
    annotationStore.isRevision = true
    annotationStore.saveCurrentTask()
    ElMessage.success('已加载数据，请进行修改')
    // 重定向到标注页面
    await router.push('/annotation')
  } catch (error) {
    ElMessage.error('加载数据失败')
  }
}

const handleDelete = async (recordId: number) => {
  try {
    await ElMessageBox.confirm(
      '确定要删除这条标注记录吗？仅草稿或不通过的记录可删除。',
      '删除确认',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await api.delete(`/api/annotation/${recordId}`)
    ElMessage.success('删除成功')
    await loadHistory()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.response?.data?.detail || '删除失败')
    }
  }
}
</script>

<style scoped>
.pagination {
  margin-top: 18px;
}
</style>
