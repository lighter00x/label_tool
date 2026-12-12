import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/pages/Login.vue'),
    meta: { requiresAuth: false },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/pages/Register.vue'),
    meta: { requiresAuth: false },
  },
  {
    path: '/',
    component: () => import('@/layout/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: 'annotation',
        name: 'Annotation',
        component: () => import('@/pages/Annotation.vue'),
        meta: { requiresRole: 'annotator' },
      },
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/pages/Dashboard.vue'),
      },
      {
        path: 'history',
        name: 'History',
        component: () => import('@/pages/History.vue'),
        meta: { requiresRole: 'annotator' },
      },
      {
        path: 'profile',
        name: 'Profile',
        component: () => import('@/pages/Profile.vue'),
      },
      {
        path: 'admin/users',
        name: 'AdminUsers',
        component: () => import('@/pages/AdminUsers.vue'),
        meta: { requiresRole: 'admin' },
      },
      {
        path: 'admin/scanner',
        name: 'AdminScanner',
        component: () => import('@/pages/AdminScanner.vue'),
        meta: { requiresRole: 'admin' },
      },
      {
        path: 'admin/annotation-list',
        name: 'AdminAnnotationList',
        component: () => import('@/pages/AdminAnnotationList.vue'),
        meta: { requiresRole: 'admin' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: () => {
      const userStore = useUserStore()
      if (!userStore.isLoggedIn) {
        return '/login'
      }
      // 管理员重定向到看板，标注员重定向到标注页面
      return userStore.isAdmin ? '/dashboard' : '/annotation'
    },
  },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

// 导航守卫
router.beforeEach((to, _from, next) => {
  const userStore = useUserStore()

  if (to.meta.requiresAuth && !userStore.isLoggedIn) {
    next('/login')
  } else if (to.meta.requiresRole && userStore.user?.role !== to.meta.requiresRole) {
    // 没有权限时，根据用户角色重定向到相应页面
    next(userStore.isAdmin ? '/dashboard' : '/annotation')
  } else {
    next()
  }
})

export default router
