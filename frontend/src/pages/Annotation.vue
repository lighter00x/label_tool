<template>
  <div class="annotation-page">
    <div class="page-header">
      <div class="header-left">
        <div class="page-badge">
          <el-icon><EditPen /></el-icon>
        </div>
        <div>
          <h2>标注工作台</h2>
          <p class="subtitle">{{ currentTitle || '等待加载标注任务' }}</p>
        </div>
      </div>
      <div class="header-actions">
        <el-tag :type="isRevision ? 'primary' : 'warning'" effect="plain" round>
          {{ isRevision ? '二次修改' : '标注中' }}
        </el-tag>
      </div>
    </div>

    <div class="annotation-container">
      <div class="work-panel">
        <div class="panel-head">
          <div class="panel-head-title">
            <el-icon><Document /></el-icon>
            <span>标注数据</span>
          </div>
          <span v-if="currentTitle" class="title-text">{{ currentTitle }}</span>
        </div>
        <JSONTable
          v-if="currentData"
          :data="currentData"
          @update="handleDataUpdate"
        />
        <div v-else class="empty-state">
          <el-icon><Document /></el-icon>
          <p>暂无标注数据</p>
        </div>
      </div>

      <div class="work-panel">
        <div class="panel-head">
          <div class="panel-head-title">
            <el-icon><PictureFilled /></el-icon>
            <span>参考文件</span>
          </div>
          <el-tag v-if="pdfUrl" size="small" effect="plain">PDF</el-tag>
        </div>
        <PDFViewer v-if="pdfUrl" :pdf-url="pdfUrl" />
        <div v-else class="empty-state">
          <el-icon><PictureFilled /></el-icon>
          <p>暂无PDF文件</p>
        </div>
      </div>
    </div>

    <div class="action-bar">
      <el-button class="action-btn" @click="handleSave" :loading="savingLoading" :disabled="actionLoading">
        <el-icon><EditPen /></el-icon>
        {{ isRevision ? '保存修改' : '保存草稿' }}
      </el-button>
      <template v-if="!isRevision">
        <el-button class="action-btn" type="success" @click="handlePass" :loading="passingLoading" :disabled="actionLoading">
          <el-icon><Check /></el-icon>
          通过
        </el-button>
        <el-button class="action-btn" type="danger" @click="handleReject" :disabled="actionLoading">
          <el-icon><Close /></el-icon>
          不通过
        </el-button>
        <el-button class="action-btn" type="warning" plain @click="handlePending" :disabled="actionLoading">
          <el-icon><Clock /></el-icon>
          待审核
        </el-button>
      </template>
      <el-button v-else class="action-btn" type="primary" @click="handleSubmitRevision" :loading="actionLoading">
        <el-icon><Check /></el-icon>
        提交修改
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useAnnotationStore } from '@/stores/annotation'
import { ElMessage } from 'element-plus'
import JSONTable from '@/components/JSONTable.vue'
import PDFViewer from '@/components/PDFViewer.vue'
import {
  EditPen,
  Document,
  PictureFilled,
  Check,
  Close,
  Clock,
} from '@element-plus/icons-vue'

const annotationStore = useAnnotationStore()

const currentData = ref<Record<string, any> | null>(null)
const currentTitle = ref('')
const pdfUrl = ref('')
const savingLoading = ref(false)
const passingLoading = ref(false)
const actionLoading = ref(false)

const isRevision = computed(() => annotationStore.isRevision)

onMounted(async () => {
  // 先尝试从sessionStorage恢复之前的任务
  annotationStore.restoreCurrentTask()

  if (annotationStore.currentData) {
    // 恢复之前的任务数据
    currentData.value = annotationStore.currentData
    currentTitle.value = annotationStore.currentTask?.title || ''
    pdfUrl.value = annotationStore.currentTask?.pdf_url || ''
  } else {
    // 没有保存的数据，加载新任务
    await loadNextTask()
  }
})

const loadNextTask = async () => {
  try {
    const task = await annotationStore.getNextTask()
    currentData.value = task.json_data
    currentTitle.value = task.title
    pdfUrl.value = task.pdf_url || ''
  } catch (error: any) {
    currentData.value = null
    currentTitle.value = ''
    pdfUrl.value = ''
    if (error.response?.status === 404) {
      ElMessage.info('暂无待标注任务')
    } else {
      ElMessage.error(error.response?.data?.detail || '加载任务失败')
    }
  }
}

const handleDataUpdate = (newData: Record<string, any>) => {
  currentData.value = newData
  // 同时更新store并保存到sessionStorage
  annotationStore.currentData = newData
  annotationStore.saveCurrentTask()
}

const handleSave = async () => {
  savingLoading.value = true
  try {
    await annotationStore.saveAnnotation(currentData.value!)
    ElMessage.success(isRevision.value ? '修改已保存' : '保存成功')
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || error.message || '保存失败')
  } finally {
    savingLoading.value = false
  }
}

const handlePass = async () => {
  passingLoading.value = true
  actionLoading.value = true
  try {
    await annotationStore.submitAnnotation('passed')
    ElMessage.success('已通过，加载下一条')
    await loadNextTask()
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || error.message || '提交失败')
  } finally {
    passingLoading.value = false
    actionLoading.value = false
  }
}

const handleReject = async () => {
  actionLoading.value = true
  try {
    await annotationStore.submitAnnotation('rejected')
    ElMessage.success('已标记不通过，加载下一条')
    await loadNextTask()
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || error.message || '提交失败')
  } finally {
    actionLoading.value = false
  }
}

const handlePending = async () => {
  actionLoading.value = true
  try {
    await annotationStore.submitAnnotation('pending')
    ElMessage.success('已提交待审核，加载下一条')
    await loadNextTask()
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || error.message || '提交失败')
  } finally {
    actionLoading.value = false
  }
}

const handleSubmitRevision = async () => {
  if (!annotationStore.recordId) {
    ElMessage.error('当前没有可提交的修改任务')
    return
  }

  actionLoading.value = true
  try {
    await annotationStore.submitRevised(annotationStore.recordId)
    annotationStore.clearCurrentTask()
    ElMessage.success('修改已提交')
    await loadNextTask()
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '提交失败')
  } finally {
    actionLoading.value = false
  }
}
</script>

<style scoped>
.annotation-page {
  display: flex;
  flex-direction: column;
  gap: 18px;
  height: 100%;
  min-height: calc(100vh - 110px);
}

.annotation-container {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
  flex: 1;
  min-height: 0;
}

.work-panel {
  display: flex;
  flex-direction: column;
  background: #fff;
  border: 1px solid var(--border-soft);
  border-radius: var(--card-radius);
  box-shadow: var(--card-shadow);
  overflow: hidden;
  min-height: 420px;
}

.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 20px;
  background: linear-gradient(135deg, #f8fbff 0%, #eef4fe 100%);
  border-bottom: 1px solid var(--border-soft);
}

.panel-head-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  color: #0f2a5c;
}

.panel-head-title .el-icon {
  color: #2563eb;
  font-size: 17px;
}

.title-text {
  max-width: 55%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12px;
  color: var(--text-secondary);
}

.empty-state {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: #9db1cc;
}

.empty-state .el-icon {
  font-size: 42px;
}

.empty-state p {
  font-size: 14px;
}

.action-bar {
  display: flex;
  justify-content: center;
  gap: 12px;
  padding: 16px;
  background: #fff;
  border: 1px solid var(--border-soft);
  border-radius: var(--card-radius);
  box-shadow: var(--card-shadow);
}

.action-btn {
  min-width: 120px;
  height: 42px;
}

.action-btn .el-icon {
  margin-right: 6px;
}
</style>
