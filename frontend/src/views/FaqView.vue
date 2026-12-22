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

  <div v-else class="list">
    <details v-for="(faq, index) in faqs" :key="faq.id" @toggle="handleToggle($event, faq.id)">
      <summary>
        <span class="number">{{ index + 1 }}</span>
        <span class="question">{{ faq.question }}</span>
      </summary>
      <p>{{ answers[faq.id] ?? '불러오는 중...' }}</p>
    </details>
  </div>
</template>

<style scoped>
.list {
  margin-top: 1.5rem;
  border-top: 1px solid #cfd4dc;
}
details {
  border-bottom: 1px solid #cfd4dc;
}
summary {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1.375rem 1rem;
  font-size: 1.0625rem;
  font-weight: 700;
  list-style: none;
  cursor: pointer;
}
/* 사파리의 기본 삼각형 숨김 */
summary::-webkit-details-marker {
  display: none;
}
summary:hover {
  background: var(--color-soft);
}
.number {
  display: grid;
  flex-shrink: 0;
  place-items: center;
  width: 2rem;
  height: 2rem;
  border-radius: 4px;
  background: #e3ecff;
  color: var(--color-primary);
}
.question {
  flex: 1;
}
/* 오른쪽 화살표: 펼치면 위쪽을 향함 */
summary::after {
  content: '';
  flex-shrink: 0;
  width: 0.625rem;
  height: 0.625rem;
  margin: -0.3rem 0.25rem 0;
  border-right: 2px solid currentColor;
  border-bottom: 2px solid currentColor;
  transform: rotate(45deg);
  transition: transform 0.15s;
}
details[open] summary::after {
  margin-top: 0.3rem;
  transform: rotate(-135deg);
}
/* 번호 너비만큼 들여써서 질문과 줄을 맞춤 */
details p {
  margin: 0;
  padding: 0 3rem 1.5rem 4rem;
  white-space: pre-line;
}
</style>
