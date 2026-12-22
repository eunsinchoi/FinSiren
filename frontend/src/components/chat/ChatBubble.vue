<script setup>
import FinMascot from '@/components/common/FinMascot.vue'

defineProps({ mine: { type: Boolean, default: false } })
</script>

<template>
  <div class="row" :class="{ mine }">
    <FinMascot v-if="!mine" size="2.5rem" />
    <div class="bubble"><slot /></div>
  </div>
</template>

<style scoped>
.row {
  display: flex;
  align-items: flex-start;
  gap: 0.5rem;
}
.row.mine {
  justify-content: flex-end;
}
.row img {
  flex-shrink: 0;
}
/* 받은 문자의 줄바꿈은 그대로, 긴 링크는 말풍선 안에서 줄바꿈 */
.bubble {
  max-width: 80%;
  padding: 0.75rem 1rem;
  border-radius: 4px 18px 18px;
  background: var(--bubble-bg, #dbe7ff);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.mine .bubble {
  border-radius: 18px 4px 18px 18px;
  background: var(--bubble-mine, var(--color-primary));
  color: white;
}
</style>
