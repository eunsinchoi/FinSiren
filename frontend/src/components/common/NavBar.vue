<script setup>
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import EasyModeToggle from './EasyModeToggle.vue'
import FinMascot from './FinMascot.vue'

const auth = useAuthStore()
const router = useRouter()

// 서버 로그아웃 API는 3.2에서 연결
function handleLogout() {
  auth.logout()
  router.push({ name: 'home' })
}
</script>

<template>
  <header class="navbar">
    <RouterLink :to="{ name: 'home' }" class="logo"><FinMascot /> FinSiren</RouterLink>

    <nav class="menu">
      <RouterLink :to="{ name: 'scam-list' }">사기 유형</RouterLink>
      <RouterLink v-if="auth.isLoggedIn" :to="{ name: 'post-list' }">커뮤니티</RouterLink>
      <RouterLink :to="{ name: 'faq' }">FAQ</RouterLink>
      <RouterLink v-if="auth.isLoggedIn" :to="{ name: 'history' }">내 대화 기록</RouterLink>

      <EasyModeToggle />

      <button v-if="auth.isLoggedIn" type="button" class="logout" @click="handleLogout">
        로그아웃
      </button>
      <template v-else>
        <RouterLink :to="{ name: 'login' }">로그인</RouterLink>
        <RouterLink :to="{ name: 'signup' }">회원가입</RouterLink>
      </template>
    </nav>
  </header>
</template>

<style scoped>
.navbar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem 1.5rem;
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}
.logo {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: var(--color-primary);
  font-size: 1.25rem;
  font-weight: 700;
}
.menu {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1rem;
}
.menu a.router-link-active {
  color: var(--color-primary);
  font-weight: 700;
}
.logout {
  border: none;
  background: none;
  color: var(--color-text);
}
</style>
