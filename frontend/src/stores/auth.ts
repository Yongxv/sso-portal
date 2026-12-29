import { defineStore } from 'pinia'
import client from '@/api/client'

export interface PortalUser {
  username: string
  display_name: string
  role: string
  must_change_password: boolean
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null as PortalUser | null
  }),
  getters: {
    isAdmin: (state) => state.user?.role === 'admin'
  },
  actions: {
    /** 拉取当前登录用户，成功返回 true */
    async fetchMe(): Promise<boolean> {
      try {
        const { data } = await client.get<PortalUser>('/me')
        this.user = data
        return true
      } catch {
        this.user = null
        return false
      }
    },
    async login(username: string, password: string) {
      const { data } = await client.post('/login', { username, password })
      await this.fetchMe()
      return data
    },
    async logout() {
      try {
        await client.post('/logout')
      } finally {
        this.user = null
      }
    }
  }
})
