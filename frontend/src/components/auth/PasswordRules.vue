<script setup>
import { computed } from 'vue'
import { getPasswordRules } from '@/utils/password'

const props = defineProps({ password: { type: String, required: true } })
const rules = computed(() => getPasswordRules(props.password))
</script>

<template>
  <ul class="rules">
    <li v-for="rule in rules" :key="rule.label" :class="{ ok: rule.ok }">
      {{ rule.ok ? '✓' : '○' }} {{ rule.label }}
    </li>
  </ul>
</template>

<style scoped>
.rules {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1rem;
  margin: 0.5rem 0 0;
  padding: 0;
  list-style: none;
  color: var(--color-muted);
  font-size: 0.875rem;
}
.rules .ok {
  color: var(--color-safe);
  font-weight: 700;
}
</style>
