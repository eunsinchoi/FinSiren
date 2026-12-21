<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import ChatSidebar from '@/components/chat/ChatSidebar.vue'
import NavBar from '@/components/common/NavBar.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()

// 대화 기록은 대화 화면에서만 표시 (사기 유형, 커뮤니티, FAQ에서는 숨김)
const showSidebar = computed(() => auth.isLoggedIn && ['home', 'chat'].includes(route.name))
</script>

<template>
  <NavBar />
  <div class="layout">
    <ChatSidebar v-if="showSidebar" />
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
</style>
