<script setup>
import { useRoute, useRouter } from 'vue-router'
import api from '@/api'
import { useAuthStore } from '@/stores/auth'
import EasyModeToggle from './EasyModeToggle.vue'
import FinMascot from './FinMascot.vue'
import ScrollRow from './ScrollRow.vue'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

async function handleLogout() {
  try {
    await api.post('accounts/logout/', { refresh: auth.refreshToken })
  } catch {
    // 서버 요청이 실패해도 이 기기에서는 로그아웃
  }
  auth.logout()
  router.push({ name: 'home' })
}
</script>

<template>
  <header class="navbar">
    <div class="brand">
      <RouterLink :to="{ name: 'home' }" class="logo"><FinMascot /> FinSiren</RouterLink>
      <EasyModeToggle />
    </div>

    <ScrollRow class="center">
      <nav class="menu">
        <!-- 지난 대화(/chat/:id)를 볼 때도 현재 메뉴로 표시 -->
        <RouterLink
          v-if="auth.isLoggedIn"
          :to="{ name: 'home' }"
          class="chat-link"
          :class="{ 'router-link-active': route.name === 'chat' }"
        >
          대화하기
        </RouterLink>
        <RouterLink
          v-if="auth.isLoggedIn"
          :to="{ name: 'post-list' }"
          :class="{
            'router-link-active': ['post-detail', 'post-form', 'post-edit'].includes(route.name),
          }"
        >
          커뮤니티
        </RouterLink>
        <RouterLink
          :to="{ name: 'scam-list' }"
          :class="{ 'router-link-active': route.name === 'scam-detail' }"
        >
          사기 유형
        </RouterLink>
        <RouterLink :to="{ name: 'faq' }">FAQ</RouterLink>
      </nav>
    </ScrollRow>

    <div class="menu account">
      <template v-if="auth.isLoggedIn">
        <RouterLink :to="{ name: 'mypage' }">마이페이지</RouterLink>
        <button type="button" class="logout" @click="handleLogout">로그아웃</button>
      </template>
      <template v-else>
        <RouterLink :to="{ name: 'login' }">로그인</RouterLink>
        <RouterLink :to="{ name: 'signup' }">회원가입</RouterLink>
      </template>
    </div>
  </header>
</template>

<style scoped>
/* 왼쪽(로고) · 가운데(메뉴) · 오른쪽(로그인) */
.navbar {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: 0.75rem 1.5rem;
  padding: 0.75rem 1.5rem;
  background: var(--color-surface);
  border-bottom: 1px solid #6b7280;
}
.brand {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 1rem;
}
.center .menu {
  justify-content: center;
}
.account {
  justify-content: flex-end;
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
  gap: 0.5rem 1.5rem;
}
.menu a.router-link-active {
  color: var(--color-primary);
  font-weight: 700;
}
/* 가장 중요한 메뉴라 항상 파란 배경으로 강조 */
.menu a.chat-link {
  padding: 0.35rem 1rem;
  border-radius: 999px;
  background: var(--color-primary);
  color: white;
  font-weight: 700;
  transition:
    background 0.15s,
    box-shadow 0.15s;
}
/* 마우스를 올리면 굵게 (font-weight를 바꾸면 글자 폭이 변해 옆 메뉴가 밀리므로 외곽선 사용) */
.menu a:hover,
.logout:hover {
  -webkit-text-stroke: 0.7px currentColor;
}
.menu a.router-link-active:hover {
  -webkit-text-stroke: 0;
}
/* 대화하기는 이미 굵으므로 배경을 진하게 하고 그림자를 줌 */
.menu a.chat-link:hover {
  background: color-mix(in srgb, var(--color-primary) 80%, black);
  box-shadow: 0 4px 12px rgb(75 123 245 / 40%);
  -webkit-text-stroke: 0;
}
.logout {
  border: none;
  background: none;
  color: var(--color-text);
}

/* 좁은 화면: 메뉴를 둘째 줄로 내림 */
@media (max-width: 960px) {
  .navbar {
    grid-template-columns: 1fr auto;
  }
  .center {
    grid-row: 2;
    grid-column: 1 / -1;
  }
}
</style>
