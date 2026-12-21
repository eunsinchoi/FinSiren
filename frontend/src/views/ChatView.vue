<script setup>
import ChatWindow from '@/components/chat/ChatWindow.vue'
</script>

<template>
  <!-- 다른 대화를 누르면 key가 바뀌어 대화창을 새로 만듦 -->
  <ChatWindow :id="Number($route.params.id)" :key="$route.params.id" />
</template>
