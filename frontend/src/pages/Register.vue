<template>
  <div class="register-page">
    <div class="bg-glow bg-glow-1"></div>
    <div class="bg-glow bg-glow-2"></div>
    <div class="bg-grid"></div>

    <div class="particles" aria-hidden="true">
      <span
        v-for="p in particles"
        :key="p.id"
        :style="{
          left: p.left,
          width: p.size,
          height: p.size,
          animationDelay: p.delay,
          animationDuration: p.duration,
        }"
      ></span>
    </div>

    <div class="register-content">
      <div class="register-card">
        <div class="logo-mark">
          <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="12" cy="5" r="2.1" fill="currentColor"/>
            <circle cx="5" cy="10" r="2.1" fill="currentColor"/>
            <circle cx="19" cy="10" r="2.1" fill="currentColor"/>
            <circle cx="8.5" cy="18" r="2.1" fill="currentColor"/>
            <circle cx="15.5" cy="18" r="2.1" fill="currentColor"/>
            <path d="M12 7.2 6.6 8.9M12 7.2l5.4 1.7M5.9 12l1.9 4.1M18.1 12l-1.9 4.1M10.4 18h3.2M7 11.9h10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
          </svg>
        </div>

        <h1>创建账户</h1>
        <p class="subtitle">注册标注平台账号，开始数据标注工作</p>

        <el-form :model="form" @submit.prevent="handleRegister" label-position="top" class="register-form">
          <el-form-item label="账号">
            <el-input v-model="form.username" size="large" placeholder="3-50个字符">
              <template #prefix>
                <el-icon><User /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item label="真实姓名">
            <el-input v-model="form.real_name" size="large" placeholder="支持中文">
              <template #prefix>
                <el-icon><EditPen /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item label="密码">
            <el-input
              v-model="form.password"
              type="password"
              size="large"
              placeholder="最少6个字符"
              show-password
            >
              <template #prefix>
                <el-icon><Lock /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item label="确认密码">
            <el-input
              v-model="form.password_confirm"
              type="password"
              size="large"
              placeholder="再次输入密码"
              show-password
              @keyup.enter="handleRegister"
            >
              <template #prefix>
                <el-icon><Lock /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <el-button class="register-btn" type="primary" :loading="loading" @click="handleRegister">
            注 册
          </el-button>
        </el-form>

        <div class="login-line">
          已有账户？<router-link to="/login">返回登录</router-link>
        </div>
      </div>

      <div class="logo-footer">
        <div class="logo-item logo-item--light">
          <img src="/logo.png" alt="生物活性分子与成药性优化全国重点实验室" />
        </div>
        <span class="logo-divider"></span>
        <div class="logo-item logo-item--solid">
          <img src="/logo2.png" alt="暨南大学信息科学技术学院" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import { User, EditPen, Lock } from '@element-plus/icons-vue'

const router = useRouter()
const userStore = useUserStore()

const form = ref({
  username: '',
  password: '',
  password_confirm: '',
  real_name: '',
})

const loading = ref(false)

const particles = Array.from({ length: 14 }, (_, i) => ({
  id: i,
  left: `${(i * 7.3 + 3) % 100}%`,
  size: `${4 + (i % 3) * 2}px`,
  delay: `${(i * 1.6) % 14}s`,
  duration: `${11 + (i % 5) * 2.5}s`,
}))

const handleRegister = async () => {
  if (!form.value.username || !form.value.password || !form.value.real_name) {
    ElMessage.error('请填写所有必填字段')
    return
  }

  if (form.value.password !== form.value.password_confirm) {
    ElMessage.error('两次输入的密码不一致')
    return
  }

  if (form.value.password.length < 6) {
    ElMessage.error('密码至少6个字符')
    return
  }

  loading.value = true
  try {
    await userStore.register(
      form.value.username,
      form.value.password,
      form.value.real_name
    )
    ElMessage.success('注册成功，请登陆')
    router.push('/login')
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '注册失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.register-page {
  position: relative;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48px 20px;
  overflow: hidden;
  background: linear-gradient(130deg, #f2f8ff 0%, #dcecff 35%, #cfe5ff 68%, #f7fbff 100%);
  background-size: 190% 190%;
  animation: bgShift 18s ease-in-out infinite alternate;
}

@keyframes bgShift {
  from {
    background-position: 0% 35%;
  }
  to {
    background-position: 100% 65%;
  }
}

.bg-glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(100px);
  pointer-events: none;
}

.bg-glow-1 {
  width: 560px;
  height: 560px;
  background: #93c5fd;
  top: -180px;
  left: -140px;
  opacity: 0.5;
  animation: drift1 15s ease-in-out infinite alternate;
}

.bg-glow-2 {
  width: 480px;
  height: 480px;
  background: #a5f3fc;
  bottom: -200px;
  right: -140px;
  opacity: 0.4;
  animation: drift2 17s ease-in-out infinite alternate;
}

@keyframes drift1 {
  from {
    transform: translate(0, 0) scale(1);
  }
  to {
    transform: translate(70px, 45px) scale(1.12);
  }
}

@keyframes drift2 {
  from {
    transform: translate(0, 0) scale(1);
  }
  to {
    transform: translate(-55px, -35px) scale(1.1);
  }
}

.bg-grid {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(37, 99, 235, 0.06) 1px, transparent 1px),
    linear-gradient(90deg, rgba(37, 99, 235, 0.06) 1px, transparent 1px);
  background-size: 52px 52px;
  -webkit-mask-image: radial-gradient(ellipse at center, rgba(0, 0, 0, 0.85), transparent 78%);
  mask-image: radial-gradient(ellipse at center, rgba(0, 0, 0, 0.85), transparent 78%);
  pointer-events: none;
}

.particles {
  position: absolute;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
}

.particles span {
  position: absolute;
  bottom: -24px;
  border-radius: 50%;
  background: rgba(59, 130, 246, 0.5);
  box-shadow: 0 0 10px rgba(59, 130, 246, 0.35);
  opacity: 0;
  animation-name: floatUp;
  animation-timing-function: linear;
  animation-iteration-count: infinite;
}

@keyframes floatUp {
  0% {
    transform: translateY(0) scale(0.6);
    opacity: 0;
  }
  12% {
    opacity: 0.85;
  }
  80% {
    opacity: 0.45;
  }
  100% {
    transform: translateY(-105vh) scale(1.2);
    opacity: 0;
  }
}

.register-content {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 28px;
  width: 100%;
  max-width: 500px;
}

.register-card {
  width: 100%;
  max-width: 440px;
  padding: 36px 40px 30px;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.94);
  border: 1px solid rgba(255, 255, 255, 0.9);
  box-shadow:
    0 24px 60px rgba(15, 42, 92, 0.12),
    0 2px 8px rgba(15, 42, 92, 0.05);
  backdrop-filter: blur(12px);
  animation: cardIn 0.75s cubic-bezier(0.22, 0.61, 0.36, 1) both;
}

@keyframes cardIn {
  from {
    opacity: 0;
    transform: translateY(30px) scale(0.97);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.logo-mark {
  width: 52px;
  height: 52px;
  margin: 0 auto 14px;
  border-radius: 15px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  background: linear-gradient(135deg, #60a5fa 0%, #3b82f6 60%, #2563eb 100%);
  box-shadow: 0 10px 22px rgba(59, 130, 246, 0.28);
  animation: logoFloat 4.5s ease-in-out infinite;
}

@keyframes logoFloat {
  0%,
  100% {
    transform: translateY(0);
    box-shadow: 0 10px 24px rgba(37, 99, 235, 0.38);
  }
  50% {
    transform: translateY(-5px);
    box-shadow: 0 16px 30px rgba(37, 99, 235, 0.46);
  }
}

.logo-mark svg {
  width: 30px;
  height: 30px;
}

h1 {
  margin: 0 0 6px;
  text-align: center;
  font-size: 24px;
  font-weight: 700;
  letter-spacing: 1px;
  color: #0f2a5c;
}

.subtitle {
  margin: 0 0 24px;
  text-align: center;
  font-size: 13px;
  color: #64748b;
}

.register-form :deep(.el-form-item) {
  margin-bottom: 18px;
}

.register-form :deep(.el-form-item__label) {
  padding-bottom: 5px;
  font-weight: 500;
  color: #334155;
}

.register-form :deep(.el-input__wrapper) {
  padding: 4px 14px;
  border-radius: 12px;
  box-shadow: 0 0 0 1px #dbe3ef inset;
  transition: box-shadow 0.2s ease;
}

.register-form :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px #93b4f5 inset;
}

.register-form :deep(.el-input__wrapper.is-focus) {
  box-shadow:
    0 0 0 2px #2563eb inset,
    0 0 0 4px rgba(37, 99, 235, 0.12);
}

.register-form :deep(.el-input__inner) {
  height: 40px;
}

.register-form :deep(.el-input__prefix) {
  color: #94a3b8;
}

.register-btn {
  position: relative;
  overflow: hidden;
  width: 100%;
  height: 48px;
  margin-top: 8px;
  border: none;
  border-radius: 12px;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 6px;
  text-indent: 6px;
  color: #fff;
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 55%, #1e40af 100%);
  box-shadow: 0 10px 24px rgba(37, 99, 235, 0.35);
  transition: transform 0.15s ease, box-shadow 0.2s ease, background 0.2s ease;
}

.register-btn::after {
  content: '';
  position: absolute;
  top: 0;
  left: -160%;
  width: 55%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.38), transparent);
  transform: skewX(-20deg);
  transition: left 0.65s ease;
  pointer-events: none;
}

.register-btn:hover {
  transform: translateY(-1px);
  background: linear-gradient(135deg, #2f6fe4 0%, #1e40af 100%);
  box-shadow: 0 14px 30px rgba(37, 99, 235, 0.42);
}

.register-btn:hover::after {
  left: 170%;
}

.register-btn:active {
  transform: translateY(0);
}

.login-line {
  margin-top: 18px;
  text-align: center;
  font-size: 14px;
  color: #64748b;
}

.login-line a {
  margin-left: 4px;
  color: #2563eb;
  font-weight: 600;
  text-decoration: none;
  transition: color 0.2s ease;
}

.login-line a:hover {
  color: #1d4ed8;
  text-decoration: underline;
}

.logo-footer {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  padding: 14px 22px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid #dbe8fa;
  box-shadow: 0 12px 30px rgba(15, 42, 92, 0.08);
  backdrop-filter: blur(12px);
  animation: fadeUp 0.8s 0.35s cubic-bezier(0.22, 0.61, 0.36, 1) both;
}

@keyframes fadeUp {
  from {
    opacity: 0;
    transform: translateY(16px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.logo-item {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8px 14px;
  border-radius: 10px;
  transition: transform 0.2s ease;
}

.logo-item:hover {
  transform: translateY(-2px);
}

.logo-item--light {
  background: rgba(255, 255, 255, 0.95);
}

.logo-item--solid {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  box-shadow: 0 6px 14px rgba(37, 99, 235, 0.2);
}

.logo-item img {
  display: block;
  width: auto;
  height: 32px;
}

.logo-item--light img {
  height: 34px;
}

.logo-divider {
  width: 1px;
  height: 36px;
  background: #c7d9f3;
}

@media (max-width: 520px) {
  .register-card {
    padding: 30px 24px 26px;
  }

  .logo-footer {
    flex-direction: column;
    gap: 12px;
    width: 100%;
  }

  .logo-divider {
    width: 60%;
    height: 1px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .register-page,
  .bg-glow,
  .particles span,
  .register-card,
  .logo-mark,
  .logo-footer {
    animation: none !important;
  }

  .register-btn,
  .register-btn::after,
  .logo-item {
    transition: none !important;
  }
}
</style>
