import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/portal' },
    { path: '/login', name: 'login', component: () => import('@/views/Login.vue'), meta: { guest: true } },
    { path: '/portal', name: 'portal', component: () => import('@/views/Portal.vue') },
    { path: '/:pathMatch(.*)*', redirect: '/portal' }
  ]
})

// 路由守卫：未登录一律回登录页
router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (to.meta.guest) return true

  if (!auth.user) {
    const ok = await auth.fetchMe()
    if (!ok) return { name: 'login', query: { redirect: to.fullPath } }
  }
  return true
})

export default router
