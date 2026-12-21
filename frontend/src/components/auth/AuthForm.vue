<script setup>
defineProps({
  title: { type: String, required: true },
  submitLabel: { type: String, required: true },
  error: { type: String, default: '' },
  loading: { type: Boolean, default: false },
})
defineEmits(['submit'])
</script>

<template>
  <form class="card auth-form" @submit.prevent="$emit('submit')">
    <h1>{{ title }}</h1>
    <slot />
    <p v-if="error" class="error-text" role="alert">{{ error }}</p>
    <button class="btn btn-primary" :disabled="loading">
      {{ loading ? '처리 중...' : submitLabel }}
    </button>
    <slot name="footer" />
  </form>
</template>

<style scoped>
.auth-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  max-width: 420px;
  margin: 0 auto;
}
h1,
p {
  margin: 0;
}
</style>
