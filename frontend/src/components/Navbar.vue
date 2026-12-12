<template>
  <div class="navbar">
    <div class="page-title">
      <span class="title-dot"></span>
      <span>{{ currentTitle }}</span>
    </div>

    <div class="user-info">
      <div class="avatar">{{ avatarText }}</div>
      <div class="user-meta">
        <span class="name">{{ userStore.user?.real_name || userStore.user?.username }}</span>
        <span class="role">{{ roleText }}</span>
      </div>
      <el-dropdown @command="handleCommand">
        <el-button text class="more-btn">
          <el-icon><ArrowDown /></el-icon>
        </el-button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="profile">个人信息</el-dropdown-item>
            <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const titleMap: Record<string, string> = {
  '/annotation': '标注工作台',
  '/dashboard': '数据看板',
  '/history': '标注历史',
  '/profile': '个人信息',
  '/admin/users': '用户管理',
  '/admin/scanner': '数据扫描',
  '/admin/annotation-list': '标注管理',
}

const currentTitle = computed(() => titleMap[route.path] || '标注平台')
const roleText = computed(() => (userStore.isAdmin ? '管理员' : '标注员'))
const avatarText = computed(() => {
  const name = userStore.user?.real_name || userStore.user?.username || '?'
  return name.slice(0, 1).toUpperCase()
})

const handleCommand = (command: string) => {
  if (command === 'logout') {
    userStore.logout()
    ElMessage.success('已退出登录')
    router.push('/login')
  } else if (command === 'profile') {
    router.push('/profile')
  }
}
</script>

<style scoped>
.navbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 100%;
  padding: 0 26px;
}

.page-title {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #33517e;
  font-size: 15px;
  font-weight: 600;
}

.title-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: linear-gradient(135deg, #2563eb, #22d3ee);
  box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.12);
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.avatar {
  width: 38px;
  height: 38px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 16px;
  font-weight: 600;
  background: linear-gradient(135deg, #60a5fa 0%, #3b82f6 100%);
  box-shadow: 0 6px 14px rgba(59, 130, 246, 0.25);
}

.user-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.3;
}

.user-meta .name {
  font-size: 14px;
  font-weight: 600;
  color: #0f2a5c;
}

.user-meta .role {
  font-size: 11px;
  color: var(--text-secondary);
}

.more-btn {
  color: #64748b;
  padding: 6px;
}
</style>
