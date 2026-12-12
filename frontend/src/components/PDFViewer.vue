<template>
  <div class="pdf-viewer">
    <div v-if="loadingError" class="pdf-error">
      <p>{{ loadingError }}</p>
    </div>
    <template v-else-if="isPdfLoaded">
      <div class="pdf-toolbar">
        <el-button-group>
          <el-button @click="prevPage" :disabled="currentPage <= 1">
            上一页
          </el-button>
          <span class="page-info">{{ currentPage }} / {{ totalPages }}</span>
          <el-button @click="nextPage" :disabled="currentPage >= totalPages">
            下一页
          </el-button>
        </el-button-group>
        <el-input-number
          v-model="zoomLevel"
          :min="50"
          :max="200"
          :step="10"
          style="width: 170px"
        />
        %
      </div>
      <div class="pdf-canvas-container">
        <canvas id="pdf-canvas"></canvas>
      </div>
    </template>
    <div v-else class="pdf-loading">
      <p>加载中...</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, nextTick } from 'vue'
import { useUserStore } from '@/stores/user'
import * as pdfjsLib from 'pdfjs-dist'
import pdfWorkerUrl from 'pdfjs-dist/build/pdf.worker.min.js?url'

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfWorkerUrl

const props = defineProps<{
  pdfUrl: string
}>()

// 不使用ref存储pdfDoc，因为它会破坏PDF.js的私有成员
let pdfDoc: any = null
const currentPage = ref(1)
const totalPages = ref(0)
const zoomLevel = ref(170)
const loadingError = ref<string | null>(null)
// 用一个ref来追踪PDF是否已加载（用于v-if）
const isPdfLoaded = ref(false)

const loadPDF = async () => {
  try {
    loadingError.value = null
    const userStore = useUserStore()

    // 使用fetch获取PDF数据
    const response = await fetch(props.pdfUrl, {
      headers: {
        Authorization: `Bearer ${userStore.token}`
      }
    })

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`)
    }

    const arrayBuffer = await response.arrayBuffer()
    const uint8Array = new Uint8Array(arrayBuffer)

    console.log('PDF data loaded, bytes:', uint8Array.length)

    // 使用getDocument加载PDF
    const pdf = await pdfjsLib.getDocument({
      data: uint8Array,
    }).promise

    // 直接赋值，不经过Vue的响应式系统
    pdfDoc = pdf
    console.log('PDF document loaded, pages:', pdf.numPages)
    totalPages.value = pdf.numPages
    isPdfLoaded.value = true

    // 渲染第一页
    await renderPage(1)
  } catch (err: any) {
    console.error('加载PDF失败:', err)
    loadingError.value = `加载PDF失败: ${err.message || '未知错误'}`
  }
}

const renderPage = async (pageNum: number) => {
  if (!pdfDoc) {
    console.error('PDF document not loaded')
    return
  }

  try {
    console.log('Rendering page:', pageNum, 'Total pages:', totalPages.value)

    // 验证页码
    if (pageNum < 1 || pageNum > totalPages.value) {
      throw new Error(`Invalid page number: ${pageNum}`)
    }

    // 等待DOM更新，确保canvas元素已挂载
    await nextTick()

    console.log('Getting page object...')
    // 2.x版本：getPage返回Promise
    const page = await pdfDoc.getPage(pageNum)
    console.log('Page object retrieved')

    // 再次确保canvas存在（使用循环等待）
    let canvas: HTMLCanvasElement | null = null
    let attempts = 0
    while (!canvas && attempts < 10) {
      canvas = document.getElementById('pdf-canvas') as HTMLCanvasElement
      if (!canvas) {
        await new Promise(resolve => setTimeout(resolve, 50))
      }
      attempts++
    }

    if (!canvas) {
      console.error('Canvas not found after waiting')
      return
    }
    console.log('Canvas found')

    // 2.x版本：scale参数不同
    const scale = zoomLevel.value / 100
    const viewport = page.getViewport({ scale: scale })

    canvas.width = viewport.width
    canvas.height = viewport.height

    const context = canvas.getContext('2d')
    if (!context) {
      console.error('Failed to get 2D context')
      return
    }

    console.log('Starting render task...')
    // 2.x版本：render方法返回RenderTask
    const renderTask = page.render({
      canvasContext: context,
      viewport: viewport,
    })

    await renderTask.promise
    console.log('Page rendered successfully')
    currentPage.value = pageNum
  } catch (err: any) {
    console.error('渲染页面失败:', err)
    console.error('Stack:', err.stack)
    loadingError.value = `渲染页面失败: ${err.message || '未知错误'}`
  }
}

const nextPage = async () => {
  if (currentPage.value < totalPages.value) {
    await renderPage(currentPage.value + 1)
  }
}

const prevPage = async () => {
  if (currentPage.value > 1) {
    await renderPage(currentPage.value - 1)
  }
}

// 监听缩放变化
watch(zoomLevel, async () => {
  if (pdfDoc) {
    await renderPage(currentPage.value)
  }
})

// 监听PDF URL变化
watch(() => props.pdfUrl, async () => {
  pdfDoc = null
  isPdfLoaded.value = false
  currentPage.value = 1
  totalPages.value = 0
  await loadPDF()
})

onMounted(async () => {
  await loadPDF()
})
</script>

<style scoped>
.pdf-viewer {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #f3f7fc;
}

.pdf-toolbar {
  padding: 12px 16px;
  border-bottom: 1px solid var(--border-soft);
  display: flex;
  align-items: center;
  gap: 15px;
  background: #ffffff;
}

.page-info {
  margin: 0 10px;
  color: #64748b;
  min-width: 80px;
  text-align: center;
}

.pdf-canvas-container {
  flex: 1;
  overflow: auto;
  display: flex;
  justify-content: center;
  align-items: flex-start;
  padding: 20px;
  background: #eaf0f9;
}

#pdf-canvas {
  max-width: 100%;
  box-shadow: 0 6px 20px rgba(15, 42, 92, 0.18);
  background: white;
  border-radius: 4px;
}

.pdf-error {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  background-color: #fef0f0;
  border-left: 4px solid #f56c6c;
}

.pdf-error p {
  color: #f56c6c;
  margin: 0;
  font-size: 14px;
  text-align: center;
}

.pdf-loading {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #999;
}

.pdf-loading p {
  margin: 0;
  font-size: 16px;
}
</style>
