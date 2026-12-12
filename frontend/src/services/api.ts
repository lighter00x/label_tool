import axios, { AxiosInstance, AxiosError } from 'axios'
import { useUserStore } from '@/stores/user'

const api: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '',
  timeout: 10000,
})

// 请求拦截器
api.interceptors.request.use((config) => {
  const userStore = useUserStore()
  if (userStore.token) {
    config.headers.Authorization = `Bearer ${userStore.token}`
  }
  return config
}, (error) => {
  return Promise.reject(error)
})

// 响应拦截器
api.interceptors.response.use(
  (response) => response.data,
  (error: AxiosError) => {
    const userStore = useUserStore()

    if (error.response?.status === 401) {
      userStore.logout()
      window.location.href = '/login'
    }

    return Promise.reject(error)
  }
)

export default api
