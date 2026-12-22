<script setup>
import ChatHistoryList from './ChatHistoryList.vue'
</script>

<template>
  <aside class="sidebar">
    <div class="inner">
      <RouterLink :to="{ name: 'home' }" class="btn new-chat">+ 새 대화</RouterLink>

      <h2>내 대화 기록</h2>
      <ChatHistoryList />
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  flex: 0 0 16rem;
  min-width: 0;
  border-right: 1px solid var(--color-border);
  background: var(--color-surface);
}
/* 본문을 내려도 기록은 화면에 남고, 기록이 길면 안에서만 스크롤 */
.inner {
  position: sticky;
  top: 0;
  max-height: 100vh;
  padding: 1rem;
  overflow-y: auto;
}
.new-chat {
  display: block;
}
h2 {
  margin: 1.5rem 0 0.5rem;
  padding: 0 0.75rem;
  color: var(--color-muted);
  font-size: 0.875rem;
}

/* 좁은 화면에서는 숨기고 상단의 ≡ 버튼(HistoryDrawer)을 사용 */
@media (max-width: 960px) {
  .sidebar {
    display: none;
  }
}
</style>
