<template>
  <div class="main-layout">
    <el-container class="layout-container">
      <el-aside width="250px" class="sidebar-wrap">
        <Sidebar />
      </el-aside>
      <el-container class="right-container">
        <el-header height="66px" class="header">
          <Navbar />
        </el-header>
        <el-main class="main">
          <router-view v-slot="{ Component }">
            <transition name="page-fade" mode="out-in">
              <component :is="Component" />
            </transition>
          </router-view>
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup lang="ts">
import Sidebar from '@/components/Sidebar.vue'
import Navbar from '@/components/Navbar.vue'
</script>

<style scoped>
.main-layout {
  height: 100vh;
  overflow: hidden;
}

.layout-container {
  height: 100%;
}

.sidebar-wrap {
  background: linear-gradient(180deg, #f9fcff 0%, #eff6ff 55%, #e8f2ff 100%);
  border-right: 1px solid #dbe8fa;
  overflow-y: auto;
  box-shadow: 2px 0 18px rgba(15, 42, 92, 0.05);
  z-index: 2;
}

.right-container {
  height: 100%;
  min-width: 0;
}

.header {
  height: 66px;
  padding: 0;
  background: rgba(255, 255, 255, 0.92);
  border-bottom: 1px solid var(--border-soft);
  backdrop-filter: blur(10px);
  box-shadow: 0 2px 12px rgba(15, 42, 92, 0.05);
  z-index: 1;
}

.main {
  padding: 22px 26px;
  overflow-y: auto;
  background:
    radial-gradient(circle at 88% 6%, rgba(147, 197, 253, 0.2), transparent 32%),
    radial-gradient(circle at 4% 96%, rgba(165, 243, 252, 0.18), transparent 30%),
    #f5f9ff;
}

@media (max-width: 900px) {
  .sidebar-wrap {
    width: 72px !important;
  }

  .main {
    padding: 14px;
  }
}
</style>
