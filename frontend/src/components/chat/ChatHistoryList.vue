<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getErrorMessage } from '@/api'
import { useChatStore } from '@/stores/chat'

const chat = useChatStore()
const route = useRoute()
const router = useRouter()
const loading = ref(chat.conversations.length === 0)
const error = ref('')
const riskLabels = { high: '위험', medium: '주의', low: '위험 미탐지', unknown: '판단 어려움' }

onMounted(async () => {
  try {
    await chat.fetchConversations()
  } catch (err) {
    error.value = getErrorMessage(err)
  } finally {
    loading.value = false
  }
})

async function handleDelete(item) {
  if (!window.confirm(`'${item.title}' 대화를 삭제할까요?\n삭제하면 되돌릴 수 없어요.`)) return
  try {
    await chat.remove(item.id)
    // 보고 있던 대화를 지웠으면 새 대화로 이동
    if (Number(route.params.id) === item.id) router.push({ name: 'home' })
  } catch (err) {
    window.alert(getErrorMessage(err))
  }
}

function formatDate(value) {
  return new Date(value).toLocaleDateString('ko-KR', { month: 'long', day: 'numeric' })
}
</script>

<template>
  <p v-if="loading" class="notice">불러오는 중...</p>
  <p v-else-if="error" class="error-text">{{ error }}</p>
  <p v-else-if="chat.conversations.length === 0" class="notice">아직 나눈 대화가 없어요</p>

  <nav v-else aria-label="내 대화 기록">
    <div v-for="item in chat.conversations" :key="item.id" class="item">
      <RouterLink :to="{ name: 'chat', params: { id: item.id } }" class="link">
        <span class="title">{{ item.title }}</span>
        <small>
          {{ formatDate(item.updated_at) }}
          <span v-if="riskLabels[item.risk_level]"> · {{ riskLabels[item.risk_level] }}</span>
        </small>
      </RouterLink>
      <button
        type="button"
        class="delete"
        :aria-label="`${item.title} 삭제`"
        @click="handleDelete(item)"
      >
        삭제
      </button>
    </div>
  </nav>
</template>

<style scoped>
.notice {
  padding: 0 0.75rem;
  color: var(--color-muted);
  font-size: 0.875rem;
}
.item {
  display: flex;
  align-items: center;
  border-radius: 8px;
}
.item:hover {
  background: var(--color-soft);
}
.item:has(.router-link-active) {
  background: #dbe7ff;
}
.link {
  flex: 1;
  min-width: 0;
  padding: 0.6rem 0.25rem 0.6rem 0.75rem;
}
.link.router-link-active {
  font-weight: 700;
}
.delete {
  flex-shrink: 0;
  padding: 0.5rem;
  border: none;
  border-radius: 8px;
  background: none;
  color: var(--color-muted);
  font-size: 0.8rem;
}
.delete:hover {
  color: #c62828;
}
.title {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.item small {
  color: var(--color-muted);
  font-weight: 400;
}
</style>
