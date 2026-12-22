<script setup>
import { useRoute } from 'vue-router'
import ChatWindow from '@/components/chat/ChatWindow.vue'
import ModeSelect from '@/components/chat/ModeSelect.vue'
import LandingHero from '@/components/home/LandingHero.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
</script>

<template>
  <!-- 로그인하면 모드를 고른 뒤 새 대화, 비회원에게는 서비스 소개 -->
  <template v-if="auth.isLoggedIn">
    <ChatWindow v-if="['voice', 'text'].includes(route.query.mode)" :mode="route.query.mode" />
    <ModeSelect v-else />
  </template>
  <LandingHero v-else />
</template>
