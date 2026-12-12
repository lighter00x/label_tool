<template>
  <div class="sidebar" :class="{ collapsed: isCollapse }">
    <div class="brand">
      <div class="brand-logo">
        <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <circle cx="12" cy="5" r="2.1" fill="currentColor"/>
          <circle cx="5" cy="10" r="2.1" fill="currentColor"/>
          <circle cx="19" cy="10" r="2.1" fill="currentColor"/>
          <circle cx="8.5" cy="18" r="2.1" fill="currentColor"/>
          <circle cx="15.5" cy="18" r="2.1" fill="currentColor"/>
          <path d="M12 7.2 6.6 8.9M12 7.2l5.4 1.7M5.9 12l1.9 4.1M18.1 12l-1.9 4.1M10.4 18h3.2M7 11.9h10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
        </svg>
      </div>
      <div class="brand-text">
        <h2>标注平台</h2>
        <span>Label Platform</span>
      </div>
    </div>

    <el-menu
      :default-active="activeMenu"
      router
      class="el-menu-vertical"
      :collapse="isCollapse"
      :collapse-transition="false"
    >
      <el-menu-item v-if="isAnnotator" index="/annotation">
        <el-icon><Document /></el-icon>
        <span>标注页面</span>
      </el-menu-item>

      <el-menu-item index="/dashboard">
        <el-icon><DataAnalysis /></el-icon>
        <span>数据看板</span>
      </el-menu-item>

      <el-menu-item v-if="isAnnotator" index="/history">
        <el-icon><DocumentCopy /></el-icon>
        <span>标注历史</span>
      </el-menu-item>

      <el-menu-item index="/profile">
        <el-icon><User /></el-icon>
        <span>个人信息</span>
      </el-menu-item>

      <el-divider v-if="isAdmin" class="menu-divider" />

      <el-submenu v-if="isAdmin" index="admin">
        <template #title>
          <el-icon><Setting /></el-icon>
          <span>管理控制台</span>
        </template>
        <el-menu-item index="/admin/users">用户管理</el-menu-item>
        <el-menu-item index="/admin/annotation-list">标注管理</el-menu-item>
        <el-menu-item index="/admin/scanner">数据扫描</el-menu-item>
      </el-submenu>
    </el-menu>

    <div class="sidebar-footer">
      <span>数据标注与质量管理</span>
      <em>v1.0</em>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import {
  Document,
  DataAnalysis,
  DocumentCopy,
  User,
  Setting,
} from '@element-plus/icons-vue'

const route = useRoute()
const userStore = useUserStore()

const isAnnotator = computed(() => userStore.isAnnotator)
const isAdmin = computed(() => userStore.isAdmin)
const activeMenu = computed(() => route.path)

const isCollapse = ref(false)

const updateCollapse = () => {
  isCollapse.value = window.innerWidth < 900
}

onMounted(() => {
  updateCollapse()
  window.addEventListener('resize', updateCollapse)
})

onUnmounted(() => {
  window.removeEventListener('resize', updateCollapse)
})
</script>

<style scoped>
.sidebar {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: 22px 14px 18px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 2px 10px 22px;
  border-bottom: 1px solid #e2ecf8;
  margin-bottom: 18px;
}

.brand-logo {
  width: 44px;
  height: 44px;
  border-radius: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  background: linear-gradient(135deg, #60a5fa 0%, #3b82f6 60%, #2563eb 100%);
  box-shadow: 0 8px 18px rgba(59, 130, 246, 0.3);
  flex-shrink: 0;
}

.brand-logo svg {
  width: 26px;
  height: 26px;
}

.brand-text h2 {
  margin: 0;
  color: #0f2a5c;
  font-size: 18px;
  font-weight: 700;
  letter-spacing: 1px;
}

.brand-text span {
  font-size: 11px;
  color: #8aa3c4;
  letter-spacing: 1.5px;
  text-transform: uppercase;
}

:deep(.el-menu) {
  flex: 1;
  border-right: none;
  background-color: transparent;
  padding: 0 4px;
}

:deep(.el-menu-item),
:deep(.el-submenu__title) {
  height: 46px;
  line-height: 46px;
  margin-bottom: 6px;
  border-radius: 11px;
  color: #5b7395;
  transition: background 0.2s ease, color 0.2s ease;
}

:deep(.el-menu-item:hover),
:deep(.el-submenu__title:hover) {
  background: #eaf3ff !important;
  color: #2563eb;
}

:deep(.el-menu-item.is-active) {
  background: #dcebff;
  color: #1d4ed8;
  font-weight: 600;
  box-shadow: inset 0 0 0 1px #c9dffb;
}

:deep(.el-submenu .el-menu-item) {
  min-width: auto;
  height: 40px;
  line-height: 40px;
  margin: 2px 8px 4px;
  padding-left: 46px !important;
  color: #6b82a3;
}

:deep(.el-submenu .el-menu-item.is-active) {
  background: #e3efff;
  box-shadow: none;
  color: #2563eb;
}

:deep(.el-menu-item .el-icon),
:deep(.el-submenu__title .el-icon) {
  font-size: 18px;
}

.menu-divider {
  border-color: #e2ecf8;
  margin: 14px 10px;
}

.sidebar-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 12px 2px;
  border-top: 1px solid #e2ecf8;
  color: #9db1cc;
  font-size: 11px;
}

.sidebar-footer em {
  font-style: normal;
}

.sidebar.collapsed {
  padding: 16px 8px;
}

.sidebar.collapsed .brand {
  justify-content: center;
  padding: 0 0 16px;
}

.sidebar.collapsed .brand-text {
  display: none;
}

.sidebar.collapsed .sidebar-footer {
  display: none;
}

.sidebar.collapsed :deep(.el-menu) {
  padding: 0;
}

.sidebar.collapsed :deep(.el-menu-item),
.sidebar.collapsed :deep(.el-submenu__title) {
  justify-content: center;
  padding: 0 !important;
  margin-bottom: 6px;
}

.sidebar.collapsed :deep(.el-menu--collapse) {
  width: 100%;
}
</style>
