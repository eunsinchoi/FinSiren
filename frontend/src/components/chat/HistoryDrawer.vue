<script setup>
import { nextTick, ref, useTemplateRef, watch } from 'vue'
import { useRoute } from 'vue-router'
import ChatHistoryList from './ChatHistoryList.vue'

// 좁은 화면에서 사이드바(ChatSidebar) 대신 ≡ 버튼으로 여는 대화 기록 창
const route = useRoute()
const dialog = useTemplateRef('dialog')
const isOpen = ref(false) // 열 때마다 목록을 새로 받아오도록 v-if에 사용

async function open() {
  isOpen.value = true
  await nextTick()
  dialog.value.showModal()
}

function close() {
  dialog.value?.close()
}

// 창 바깥(어두운 부분)을 누르거나 대화를 고르면 닫음
function handleClick(event) {
  if (event.target === dialog.value || event.target.closest('a')) close()
}

watch(() => route.fullPath, close)
</script>

<template>
  <div class="bar">
    <button
      type="button"
      class="menu-button"
      aria-label="내 대화 기록 열기"
      aria-haspopup="dialog"
      @click="open"
    >
      <span class="lines"></span>
    </button>
  </div>

  <dialog ref="dialog" aria-label="내 대화 기록" @click="handleClick" @close="isOpen = false">
    <div v-if="isOpen" class="inner">
      <header>
        <h2>내 대화 기록</h2>
        <button type="button" class="close" aria-label="닫기" @click="close">✕</button>
      </header>
      <RouterLink :to="{ name: 'home' }" class="btn new-chat">+ 새 대화</RouterLink>
      <ChatHistoryList />
    </div>
  </dialog>
</template>

<style scoped>
/* NavBar 바로 아래 줄. 대화를 내려도 위에 남아 있음 */
.bar {
  position: sticky;
  top: 0;
  z-index: 1;
  padding: 0.375rem 1rem;
  background: var(--color-bg);
}
.menu-button,
.close {
  display: grid;
  place-items: center;
  width: 2.5rem;
  height: 2.5rem;
  padding: 0;
  border: none;
  border-radius: 8px;
  background: none;
  color: var(--color-text);
}
.menu-button:hover,
.close:hover {
  background: var(--color-soft);
}
/* 가로줄 세 개 */
.lines {
  width: 1.25rem;
  height: 0.875rem;
  border-block: 2px solid currentColor;
  background: linear-gradient(currentColor, currentColor) center / 100% 2px no-repeat;
}

dialog {
  width: min(20rem, 85vw);
  max-width: none;
  height: 100dvh;
  max-height: none;
  margin: 0;
  padding: 0;
  border: none;
  background: var(--color-surface);
  color: var(--color-text);
}
dialog[open] {
  animation: slide-in 0.2s ease-out;
}
dialog::backdrop {
  background: rgb(0 0 0 / 45%);
}
@keyframes slide-in {
  from {
    transform: translateX(-100%);
  }
}
.inner {
  min-height: 100%;
  padding: 1rem;
}
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
h2 {
  margin: 0;
  font-size: 1.125rem;
}
.new-chat {
  display: block;
  margin: 0.75rem 0 1rem;
}

/* 넓은 화면에서는 사이드바가 있으므로 버튼을 숨김 */
@media (min-width: 961px) {
  .bar {
    display: none;
  }
}
@media (prefers-reduced-motion: reduce) {
  dialog[open] {
    animation: none;
  }
}
</style>
