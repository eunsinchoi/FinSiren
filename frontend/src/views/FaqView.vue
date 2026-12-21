<script setup>
import { onMounted, ref } from 'vue'
import api, { getErrorMessage } from '@/api'

const faqs = ref([])
const answers = ref({}) // { 질문 id: 답변 }
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    const { data } = await api.get('faq/')
    faqs.value = data
  } catch (err) {
    error.value = getErrorMessage(err)
  } finally {
    loading.value = false
  }
})

// 목록에는 답변이 없어서 처음 펼칠 때 한 번만 받아옴
async function handleToggle(event, id) {
  if (!event.target.open || answers.value[id]) return
  try {
    const { data } = await api.get(`faq/${id}/`)
    answers.value[id] = data.answer
  } catch (err) {
    event.target.open = false
    window.alert(getErrorMessage(err))
  }
}
</script>

<template>
  <h1>자주 묻는 질문</h1>

  <p v-if="loading">불러오는 중...</p>
  <p v-else-if="error" class="error-text">{{ error }}</p>
  <p v-else-if="faqs.length === 0">아직 등록된 질문이 없어요.</p>

  <template v-else>
    <details v-for="faq in faqs" :key="faq.id" class="card" @toggle="handleToggle($event, faq.id)">
      <summary>{{ faq.question }}</summary>
      <p>{{ answers[faq.id] ?? '불러오는 중...' }}</p>
    </details>
  </template>
</template>

<style scoped>
.card {
  margin-bottom: 0.75rem;
  padding: 1.25rem 1.5rem;
}
summary {
  font-weight: 700;
  cursor: pointer;
}
.card p {
  margin: 1rem 0 0;
  white-space: pre-line;
}
</style>
