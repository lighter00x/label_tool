import { defineStore } from 'pinia'
import api from '@/services/api'
import { User } from '@/types'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    user: JSON.parse(localStorage.getItem('user') || 'null') as User | null,
  }),

  getters: {
    isLoggedIn: (state) => !!state.token,
    isAdmin: (state) => state.user?.role === 'admin',
    isAnnotator: (state) => state.user?.role === 'annotator',
  },

  actions: {
    async login(username: string, password: string) {
      const response: any = await api.post('/api/auth/login', {
        username,
        password,
      })

      this.token = response.access_token
      this.user = response.user

      localStorage.setItem('token', this.token)
      localStorage.setItem('user', JSON.stringify(this.user))

      return response
    },

    async register(username: string, password: string, real_name: string) {
      return await api.post('/api/auth/register', {
        username,
        password,
        real_name,
      })
    },

    async getCurrentUser() {
      const response: any = await api.get('/api/auth/me')
      this.user = response
      localStorage.setItem('user', JSON.stringify(this.user))
      return response
    },

    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    },

    async changePassword(old_password: string, new_password: string) {
      return await api.put('/api/auth/password', {
        old_password,
        new_password,
      })
    },
  },
})
