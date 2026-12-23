import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes = [
  { path: '/', name: 'home', component: () => import('@/views/HomeView.vue') },
  { path: '/login', name: 'login', component: () => import('@/views/LoginView.vue') },
  { path: '/signup', name: 'signup', component: () => import('@/views/SignupView.vue') },

  {
    path: '/chat/:id',
    name: 'chat',
    component: () => import('@/views/ChatView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/history',
    name: 'history',
    component: () => import('@/views/HistoryView.vue'),
    meta: { requiresAuth: true },
  },

  {
    path: '/mypage',
    name: 'mypage',
    component: () => import('@/views/MyPageView.vue'),
    meta: { requiresAuth: true },
  },

  { path: '/scams', name: 'scam-list', component: () => import('@/views/ScamListView.vue') },
  {
    path: '/scams/:id',
    name: 'scam-detail',
    component: () => import('@/views/ScamDetailView.vue'),
  },
  { path: '/faq', name: 'faq', component: () => import('@/views/FaqView.vue') },

  {
    path: '/community',
    name: 'post-list',
    component: () => import('@/views/PostListView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/community/write',
    name: 'post-form',
    component: () => import('@/views/PostFormView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/community/:id/edit',
    name: 'post-edit',
    component: () => import('@/views/PostFormView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/community/:id',
    name: 'post-detail',
    component: () => import('@/views/PostDetailView.vue'),
    meta: { requiresAuth: true },
  },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

// 로그인 필요 페이지 접근 제한
router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (auth.isLoggedIn && ['login', 'signup'].includes(to.name)) {
    return { name: 'home' }
  }
})

export default router
