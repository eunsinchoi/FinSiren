<script setup>
import ChatWindow from '@/components/chat/ChatWindow.vue'
import LandingHero from '@/components/home/LandingHero.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
</script>

<template>
  <!-- 로그인하면 바로 새 대화, 비회원에게는 서비스 소개 -->
  <ChatWindow v-if="auth.isLoggedIn" />
  <LandingHero v-else />
</template>
