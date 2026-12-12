import { defineStore } from 'pinia'
import api from '@/services/api'
import { SourceData, AnnotationHistory } from '@/types'

const STORAGE_KEY = 'annotation_current_task'

export const useAnnotationStore = defineStore('annotation', {
  state: () => ({
    currentTask: null as SourceData | null,
    currentData: null as Record<string, any> | null,
    recordId: null as number | null,
    isRevision: false,
    history: [] as AnnotationHistory[],
    totalHistory: 0,
  }),

  actions: {
    async getNextTask() {
      const response: any = await api.get('/api/annotation/next')
      this.currentTask = response
      this.currentData = JSON.parse(JSON.stringify(response.json_data))
      this.recordId = response.record_id
      this.isRevision = !!response.is_revision
      // 自动保存到sessionStorage
      this.saveCurrentTask()
      return response
    },

    async saveAnnotation(annotated_data: Record<string, any>) {
      if (!this.recordId) {
        throw new Error('当前没有正在进行的标注任务')
      }

      // 更新当前数据
      this.currentData = annotated_data
      // 保存到sessionStorage
      this.saveCurrentTask()

      if (this.isRevision) {
        return await api.put(`/api/annotation/revise/${this.recordId}`, {
          annotated_data,
        })
      }

      return await api.put(`/api/annotation/save/${this.recordId}`, {
        annotated_data,
      })
    },

    async submitAnnotation(action: 'passed' | 'rejected' | 'pending') {
      if (!this.recordId) {
        throw new Error('当前没有正在进行的标注任务')
      }

      const result = await api.put(`/api/annotation/submit/${this.recordId}`, {
        action,
      })
      // 提交后清理sessionStorage
      this.clearCurrentTask()
      return result
    },

    async getHistory(skip = 0, limit = 100) {
      const response: any = await api.get('/api/annotation/history', {
        params: { skip, limit },
      })

      this.history = response.history
      this.totalHistory = response.total

      return response
    },

    async getDetail(record_id: number) {
      return await api.get(`/api/annotation/detail/${record_id}`)
    },

    async reviseAnnotation(record_id: number, annotated_data: Record<string, any>) {
      return await api.put(`/api/annotation/revise/${record_id}`, {
        annotated_data,
      })
    },

    async submitRevised(record_id: number) {
      return await api.put(`/api/annotation/revise/${record_id}/submit`)
    },

    // 保存当前任务到sessionStorage
    saveCurrentTask() {
      if (this.currentTask && this.currentData) {
        const data = {
          currentTask: this.currentTask,
          currentData: this.currentData,
          recordId: this.recordId,
          isRevision: this.isRevision,
          timestamp: new Date().getTime(),
        }
        sessionStorage.setItem(STORAGE_KEY, JSON.stringify(data))
      }
    },

    // 从sessionStorage恢复当前任务
    restoreCurrentTask() {
      const stored = sessionStorage.getItem(STORAGE_KEY)
      if (stored) {
        try {
          const data = JSON.parse(stored)
          this.currentTask = data.currentTask
          this.currentData = data.currentData
          this.recordId = data.recordId
          this.isRevision = !!data.isRevision
        } catch (error) {
          console.error('Failed to restore task from sessionStorage:', error)
        }
      }
    },

    // 清理sessionStorage中的当前任务
    clearCurrentTask() {
      this.currentTask = null
      this.currentData = null
      this.recordId = null
      this.isRevision = false
      sessionStorage.removeItem(STORAGE_KEY)
    },
  },
})
