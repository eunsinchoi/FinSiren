<script setup>
import ChatWindow from '@/components/chat/ChatWindow.vue'
</script>

<template>
  <!-- 다른 대화를 누르면 key가 바뀌어 대화창을 새로 만듦. 대화 기록에서 열면 채팅 모드로 시작 -->
  <ChatWindow
    :id="Number($route.params.id)"
    :key="$route.params.id"
    :mode="$route.query.mode === 'voice' ? 'voice' : 'text'"
  />
</template>
