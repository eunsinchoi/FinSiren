<script setup>
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
</script>

<template>
  <button
    type="button"
    class="toggle"
    :aria-pressed="auth.easyMode"
    @click="auth.easyMode = !auth.easyMode"
  >
    쉬운 화면
    <span class="state" :class="{ on: auth.easyMode }">{{ auth.easyMode ? 'ON' : 'OFF' }}</span>
  </button>
</template>

<style scoped>
.toggle {
  padding: 0.3rem 0.6rem;
  border: 1px solid var(--color-border);
  border-radius: 999px;
  background: var(--color-surface);
  color: var(--color-text);
}
.state {
  margin-left: 0.3rem;
  padding: 0.1rem 0.5rem;
  border-radius: 999px;
  background: var(--color-muted);
  color: white;
  font-size: 0.8rem;
}
.state.on {
  background: var(--color-primary);
}
</style>
