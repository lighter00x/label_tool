<template>
  <div class="page admin-users-page">
    <div class="page-header">
      <div class="header-left">
        <div class="page-badge">
          <el-icon><UserFilled /></el-icon>
        </div>
        <div>
          <h2>用户管理</h2>
          <p class="subtitle">管理系统用户账号、角色与状态</p>
        </div>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="showCreateDialog">
          <el-icon><Plus /></el-icon>
          添加用户
        </el-button>
      </div>
    </div>

    <div class="panel">
      <el-table :data="users" stripe>
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="username" label="用户名" min-width="140">
          <template #default="{ row }">
            <div class="user-cell">
              <span class="user-dot">{{ (row.real_name || row.username).slice(0, 1) }}</span>
              <span>{{ row.username }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="real_name" label="真实姓名" min-width="120" />
        <el-table-column prop="role" label="角色" width="120">
          <template #default="{ row }">
            <el-tag :type="row.role === 'admin' ? 'danger' : 'primary'" effect="light" round>
              {{ row.role === 'admin' ? '管理员' : '标注员' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="is_active" label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" effect="light" round>
              {{ row.is_active ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="230" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleEditPassword(row)">改密码</el-button>
            <el-button link :type="row.is_active ? 'warning' : 'success'" @click="handleToggleStatus(row)">
              {{ row.is_active ? '禁用' : '启用' }}
            </el-button>
            <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        :page-size="pageSize"
        :total="totalUsers"
        layout="total, prev, pager, next"
        @current-change="loadUsers"
        class="pagination"
      />
    </div>

    <!-- 创建用户对话框 -->
    <el-dialog v-model="createDialogVisible" title="添加用户" width="460px">
      <el-form :model="createForm" label-width="90px">
        <el-form-item label="用户名">
          <el-input v-model="createForm.username" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="真实姓名">
          <el-input v-model="createForm.real_name" placeholder="请输入真实姓名" />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="createForm.role">
            <el-option label="标注员" value="annotator" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleCreateUser">创建</el-button>
      </template>
    </el-dialog>

    <!-- 修改密码对话框 -->
    <el-dialog v-model="passwordDialogVisible" title="修改密码" width="420px">
      <el-form :model="passwordForm" label-width="90px">
        <el-form-item label="新密码">
          <el-input v-model="passwordForm.new_password" type="password" show-password placeholder="最少6个字符" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="passwordDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleChangeUserPassword">修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '@/services/api'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UserFilled, Plus } from '@element-plus/icons-vue'

const users = ref<any[]>([])
const totalUsers = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)

const createDialogVisible = ref(false)
const passwordDialogVisible = ref(false)

const createForm = ref({
  username: '',
  real_name: '',
  role: 'annotator',
})

const passwordForm = ref({
  new_password: '',
  userId: 0,
})

onMounted(() => {
  loadUsers()
})

const loadUsers = async () => {
  try {
    const skip = (currentPage.value - 1) * pageSize.value
    const response: any = await api.get('/api/admin/users', {
      params: { skip, limit: pageSize.value },
    })
    users.value = response.users
    totalUsers.value = response.total
  } catch (error) {
    ElMessage.error('加载用户列表失败')
  }
}

const showCreateDialog = () => {
  createForm.value = { username: '', real_name: '', role: 'annotator' }
  createDialogVisible.value = true
}

const handleCreateUser = async () => {
  if (!createForm.value.username || !createForm.value.real_name) {
    ElMessage.error('请填写必填字段')
    return
  }

  try {
    const response: any = await api.post('/api/admin/users', {
      username: createForm.value.username,
      real_name: createForm.value.real_name,
      role: createForm.value.role,
    })
    ElMessage.success(`用户创建成功，临时密码: ${response.temporary_password}`)
    createDialogVisible.value = false
    await loadUsers()
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '创建失败')
  }
}

const handleEditPassword = (user: any) => {
  passwordForm.value = { new_password: '', userId: user.id }
  passwordDialogVisible.value = true
}

const handleChangeUserPassword = async () => {
  if (!passwordForm.value.new_password) {
    ElMessage.error('请输入新密码')
    return
  }

  try {
    await api.put(`/api/admin/users/${passwordForm.value.userId}/password`, {
      new_password: passwordForm.value.new_password,
    })
    ElMessage.success('密码已修改')
    passwordDialogVisible.value = false
    await loadUsers()
  } catch (error) {
    ElMessage.error('修改失败')
  }
}

const handleToggleStatus = async (user: any) => {
  try {
    await api.put(`/api/admin/users/${user.id}/status`, {
      is_active: !user.is_active,
    })
    ElMessage.success('用户状态已更新')
    await loadUsers()
  } catch (error) {
    ElMessage.error('更新失败')
  }
}

const handleDelete = async (user: any) => {
  try {
    await ElMessageBox.confirm(`确定删除用户「${user.real_name || user.username}」吗？`, '删除确认', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await api.delete(`/api/admin/users/${user.id}`)
    ElMessage.success('用户已删除')
    await loadUsers()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.response?.data?.detail || '删除失败')
    }
  }
}
</script>

<style scoped>
.user-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.user-dot {
  width: 28px;
  height: 28px;
  border-radius: 9px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  font-weight: 600;
  color: #2563eb;
  background: #eef4fe;
}

.pagination {
  margin-top: 18px;
}
</style>
