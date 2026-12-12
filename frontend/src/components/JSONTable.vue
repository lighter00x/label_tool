<template>
  <div class="json-table-container">
    <div class="table-content">
      <template v-for="(value, key) in flattenedData" :key="key">
        <div class="table-row">
          <div class="table-cell key">{{ key }}</div>
          <div class="table-cell value" @dblclick="startEdit(key)">
            <span v-if="!editingKey[key]">{{ formatValue(value) }}</span>
            <el-input
              v-else
              v-model="editingValue[key]"
              @blur="finishEdit(key)"
              @keyup.enter="finishEdit(key)"
              auto-focus
            />
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'

const props = defineProps<{
  data: Record<string, any>
}>()

const emit = defineEmits<{
  update: [data: Record<string, any>]
}>()

const editingKey = ref<Record<string, boolean>>({})
const editingValue = ref<Record<string, string>>({})

const flattenedData = computed(() => {
  const result: Record<string, any> = {}

  const flatten = (obj: any, prefix = '') => {
    if (!obj || typeof obj !== 'object') {
      return
    }

    if (Array.isArray(obj)) {
      obj.forEach((item, idx) => {
        const key = prefix ? `${prefix}[${idx}]` : `[${idx}]`
        flatten(item, key)
      })
    } else {
      Object.entries(obj).forEach(([k, v]) => {
        const key = prefix ? `${prefix}.${k}` : k
        if (typeof v === 'object' && v !== null) {
          flatten(v, key)
        } else {
          result[key] = v
        }
      })
    }
  }

  flatten(props.data)
  return result
})

const formatValue = (value: any): string => {
  if (value === null || value === undefined) {
    return 'null'
  }
  if (typeof value === 'object') {
    return JSON.stringify(value)
  }
  return String(value)
}

const startEdit = (key: string) => {
  editingKey.value[key] = true
  editingValue.value[key] = formatValue(flattenedData.value[key])
}

const finishEdit = (key: string) => {
  editingKey.value[key] = false

  // 深层更新数据
  const keys = key.split('.')
  let current = props.data
  for (let i = 0; i < keys.length - 1; i++) {
    if (!current[keys[i]]) {
      current[keys[i]] = {}
    }
    current = current[keys[i]]
  }

  const lastKey = keys[keys.length - 1]
  current[lastKey] = editingValue.value[key]

  emit('update', props.data)
}
</script>

<style scoped>
.json-table-container {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}

.table-content {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.table-row {
  display: grid;
  grid-template-columns: 200px 1fr;
  gap: 10px;
  padding: 8px;
  background-color: #fbfdff;
  border-radius: 10px;
  border: 1px solid #e8effa;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.table-row:hover {
  border-color: #c9dcf8;
  box-shadow: 0 4px 12px rgba(15, 42, 92, 0.06);
}

.table-cell {
  padding: 9px 10px;
  overflow: hidden;
}

.table-cell.key {
  font-weight: 600;
  color: #33517e;
  word-break: break-all;
  background-color: #f1f6ff;
  border-radius: 7px;
}

.table-cell.value {
  color: #475569;
  word-break: break-all;
  cursor: pointer;
  border-radius: 7px;
  transition: background-color 0.2s;
}

.table-cell.value:hover {
  background-color: #eef4fe;
}

:deep(.el-input__wrapper) {
  background-color: white;
}
</style>
