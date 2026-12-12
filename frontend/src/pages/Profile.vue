<template>
  <div class="page profile-page">
    <div class="profile-hero">
      <div class="hero-glow hero-glow-1"></div>
      <div class="hero-glow hero-glow-2"></div>

      <div class="hero-main">
        <div class="hero-avatar">{{ avatarText }}</div>
        <div class="hero-meta">
          <h2>{{ profileForm.real_name || profileForm.username || '未登录' }}</h2>
          <div class="hero-tags">
            <span class="hero-tag">@{{ profileForm.username }}</span>
            <span class="hero-tag">{{ profileForm.role }}</span>
          </div>
        </div>
      </div>

      <div class="hero-stats">
        <div class="hero-stat">
          <span class="hero-stat-value">{{ statistics.total_annotated }}</span>
          <span class="hero-stat-label">标注总数</span>
        </div>
        <div class="hero-stat">
          <span class="hero-stat-value">{{ statistics.passed }}</span>
          <span class="hero-stat-label">通过</span>
        </div>
        <div class="hero-stat">
          <span class="hero-stat-value">{{ statistics.rejected }}</span>
          <span class="hero-stat-label">不通过</span>
        </div>
        <div class="hero-stat">
          <span class="hero-stat-value">{{ statistics.revised_passed }}</span>
          <span class="hero-stat-label">修改后通过</span>
        </div>
      </div>
    </div>

    <div class="profile-grid">
      <div class="panel profile-info-panel">
        <h3 class="panel-title">基本资料</h3>
        <el-form :model="profileForm" label-position="top" class="profile-form">
          <el-form-item label="用户名">
            <el-input v-model="profileForm.username" disabled size="large">
              <template #prefix><el-icon><User /></el-icon></template>
            </el-input>
          </el-form-item>
          <el-form-item label="真实姓名">
            <el-input v-model="profileForm.real_name" placeholder="请输入真实姓名" size="large">
              <template #prefix><el-icon><EditPen /></el-icon></template>
            </el-input>
          </el-form-item>
          <el-form-item label="角色">
            <el-input v-model="profileForm.role" disabled size="large">
              <template #prefix><el-icon><Avatar /></el-icon></template>
            </el-input>
          </el-form-item>
          <el-button type="primary" class="save-btn" @click="handleSaveProfile">
            保存资料
          </el-button>
        </el-form>
      </div>

      <div class="panel password-panel">
        <h3 class="panel-title">修改密码</h3>
        <el-form :model="passwordForm" label-position="top" class="password-form">
          <el-form-item label="原密码">
            <el-input
              v-model="passwordForm.old_password"
              type="password"
              show-password
              placeholder="请输入原密码"
              size="large"
            >
              <template #prefix><el-icon><Lock /></el-icon></template>
            </el-input>
          </el-form-item>
          <el-form-item label="新密码">
            <el-input
              v-model="passwordForm.new_password"
              type="password"
              show-password
              placeholder="最少6个字符"
              size="large"
            >
              <template #prefix><el-icon><Lock /></el-icon></template>
            </el-input>
          </el-form-item>
          <el-form-item label="确认密码">
            <el-input
              v-model="passwordForm.password_confirm"
              type="password"
              show-password
              placeholder="再次输入新密码"
              size="large"
            >
              <template #prefix><el-icon><Lock /></el-icon></template>
            </el-input>
          </el-form-item>
          <el-button type="primary" plain class="save-btn" @click="handleChangePassword">
            修改密码
          </el-button>
        </el-form>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useUserStore } from '@/stores/user'
import api from '@/services/api'
import { ElMessage } from 'element-plus'
import { User, EditPen, Avatar, Lock } from '@element-plus/icons-vue'

const userStore = useUserStore()

const profileForm = ref({
  username: userStore.user?.username || '',
  real_name: userStore.user?.real_name || '',
  role: userStore.user?.role === 'admin' ? '管理员' : '标注员',
})

const statistics = ref({
  total_annotated: 0,
  passed: 0,
  rejected: 0,
  revised_passed: 0,
})

const passwordForm = ref({
  old_password: '',
  new_password: '',
  password_confirm: '',
})

const avatarText = computed(() => {
  const name = profileForm.value.real_name || profileForm.value.username || '?'
  return name.slice(0, 1).toUpperCase()
})

onMounted(async () => {
  await loadProfile()
})

const loadProfile = async () => {
  try {
    const response: any = await api.get('/api/user/profile')
    statistics.value = response.statistics

    if (response.user) {
      profileForm.value.username = response.user.username
      profileForm.value.real_name = response.user.real_name
      profileForm.value.role = response.user.role === 'admin' ? '管理员' : '标注员'
    }
  } catch (error) {
    ElMessage.error('加载个人信息失败')
  }
}

const handleSaveProfile = async () => {
  try {
    const updated: any = await api.put('/api/user/profile', {
      real_name: profileForm.value.real_name,
    })
    if (userStore.user) {
      userStore.user = { ...userStore.user, ...updated }
      localStorage.setItem('user', JSON.stringify(userStore.user))
    }
    ElMessage.success('个人信息已保存')
  } catch (error) {
    ElMessage.error('保存失败')
  }
}

const handleChangePassword = async () => {
  if (!passwordForm.value.old_password || !passwordForm.value.new_password) {
    ElMessage.error('请填写原密码和新密码')
    return
  }

  if (passwordForm.value.new_password !== passwordForm.value.password_confirm) {
    ElMessage.error('两次输入的密码不一致')
    return
  }

  try {
    await userStore.changePassword(
      passwordForm.value.old_password,
      passwordForm.value.new_password
    )
    ElMessage.success('密码已修改')
    passwordForm.value = {
      old_password: '',
      new_password: '',
      password_confirm: '',
    }
  } catch (error) {
    ElMessage.error('修改失败')
  }
}
</script>

<style scoped>
.profile-page {
  width: 100%;
}

.profile-hero {
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 28px;
  padding: 32px 36px;
  border-radius: 20px;
  background: linear-gradient(130deg, #ffffff 0%, #eaf3ff 55%, #dbeafe 100%);
  border: 1px solid #d9e8fb;
  box-shadow: 0 14px 34px rgba(15, 42, 92, 0.1);
}

.hero-glow {
  position: absolute;
  border-radius: 50%;
  pointer-events: none;
  filter: blur(55px);
}

.hero-glow-1 {
  width: 260px;
  height: 260px;
  right: 18%;
  top: -150px;
  background: rgba(147, 197, 253, 0.5);
}

.hero-glow-2 {
  width: 220px;
  height: 220px;
  right: -80px;
  bottom: -140px;
  background: rgba(165, 243, 252, 0.45);
}

.hero-main {
  position: relative;
  display: flex;
  align-items: center;
  gap: 20px;
}

.hero-avatar {
  width: 84px;
  height: 84px;
  border-radius: 26px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 34px;
  font-weight: 700;
  color: #fff;
  background: linear-gradient(135deg, #60a5fa 0%, #3b82f6 55%, #2563eb 100%);
  border: 3px solid rgba(255, 255, 255, 0.9);
  box-shadow: 0 10px 24px rgba(59, 130, 246, 0.3);
  flex-shrink: 0;
}

.hero-meta {
  min-width: 0;
}

.hero-meta h2 {
  margin: 0 0 10px;
  color: #0f2a5c;
  font-size: 24px;
  font-weight: 700;
  letter-spacing: 1px;
}

.hero-tags {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.hero-tag {
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  color: #2563eb;
  background: #eef4ff;
  border: 1px solid #d6e5fb;
  white-space: nowrap;
}

.hero-stats {
  position: relative;
  display: flex;
  align-items: center;
  gap: 0;
  padding: 6px 8px;
  border-radius: 16px;
  background: #ffffff;
  border: 1px solid #e2ecf9;
  box-shadow: 0 8px 20px rgba(15, 42, 92, 0.06);
}

.hero-stat {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  min-width: 92px;
  padding: 10px 14px;
  position: relative;
}

.hero-stat + .hero-stat::before {
  content: '';
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 1px;
  height: 30px;
  background: #e2ecf9;
}

.hero-stat-value {
  font-size: 24px;
  font-weight: 700;
  color: #1d4ed8;
  line-height: 1;
}

.hero-stat-label {
  font-size: 11px;
  color: #64748b;
  white-space: nowrap;
}

.profile-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  align-items: stretch;
}

.profile-info-panel,
.password-panel {
  min-height: 400px;
}

.profile-form,
.password-form {
  width: 100%;
}

.profile-form :deep(.el-form-item),
.password-form :deep(.el-form-item) {
  margin-bottom: 20px;
}

.profile-form :deep(.el-form-item__label),
.password-form :deep(.el-form-item__label) {
  padding-bottom: 6px;
  font-weight: 500;
  color: #334155;
}

.profile-form :deep(.el-input__wrapper),
.password-form :deep(.el-input__wrapper) {
  border-radius: 10px;
  box-shadow: 0 0 0 1px #dbe3ef inset;
}

.profile-form :deep(.el-input__wrapper.is-focus),
.password-form :deep(.el-input__wrapper.is-focus) {
  box-shadow:
    0 0 0 2px #2563eb inset,
    0 0 0 4px rgba(37, 99, 235, 0.12);
}

.profile-form :deep(.el-input__inner),
.password-form :deep(.el-input__inner) {
  height: 42px;
}

.profile-form :deep(.el-input__prefix),
.password-form :deep(.el-input__prefix) {
  color: #94a3b8;
}

.save-btn {
  width: 100%;
  height: 44px;
  margin-top: 4px;
}

@media (max-width: 1100px) {
  .profile-hero {
    flex-direction: column;
    align-items: flex-start;
  }

  .hero-stats {
    width: 100%;
    justify-content: space-around;
  }

  .profile-grid {
    grid-template-columns: 1fr;
  }

  .profile-info-panel,
  .password-panel {
    min-height: auto;
  }
}

@media (max-width: 640px) {
  .hero-main {
    flex-wrap: wrap;
  }

  .hero-stats {
    flex-wrap: wrap;
  }

  .hero-stat {
    min-width: 45%;
  }

  .hero-stat + .hero-stat::before {
    display: none;
  }
}
</style>
