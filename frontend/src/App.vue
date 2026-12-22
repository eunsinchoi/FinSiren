<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import ChatSidebar from '@/components/chat/ChatSidebar.vue'
import HistoryDrawer from '@/components/chat/HistoryDrawer.vue'
import NavBar from '@/components/common/NavBar.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()

// 대화 기록은 대화 화면에서만 표시 (사기 유형, 커뮤니티, FAQ에서는 숨김)
const showSidebar = computed(() => auth.isLoggedIn && ['home', 'chat'].includes(route.name))
</script>

<template>
  <NavBar />
  <div class="layout" :class="{ 'with-history': showSidebar }">
    <!-- 넓은 화면은 사이드바, 좁은 화면은 ≡ 버튼으로 대화 기록을 보여줌 -->
    <template v-if="showSidebar">
      <ChatSidebar />
      <HistoryDrawer />
    </template>
    <main class="container">
      <RouterView />
    </main>
  </div>
</template>

<style>
#app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}
</style>

<style scoped>
.layout {
  display: flex;
  flex: 1;
}
main {
  flex: 1;
  min-width: 0;
}

@media (max-width: 960px) {
  .with-history {
    flex-direction: column;
  }
  .with-history main {
    width: 100%;
    padding-top: 0.25rem;
  }
}
</style>
