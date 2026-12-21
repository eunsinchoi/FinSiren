<script setup>
import ChatHistoryList from '@/components/chat/ChatHistoryList.vue'
</script>

<template>
  <section class="history">
    <h1>내 대화 기록</h1>
    <div class="card">
      <ChatHistoryList />
    </div>
  </section>
</template>

<style scoped>
.history {
  max-width: 880px;
  margin: 0 auto;
}
h1 {
  margin: 0 0 1rem;
  font-size: 1.5rem;
}
.card {
  padding: 0.75rem;
}
</style>
