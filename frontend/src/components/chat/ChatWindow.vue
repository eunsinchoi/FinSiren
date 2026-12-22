<script setup>
import { nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { getErrorMessage } from '@/api'
import { useChatStore } from '@/stores/chat'
import ChatBubble from './ChatBubble.vue'

// id가 없으면 새 대화
const props = defineProps({ id: { type: Number, default: null } })

const chat = useChatStore()
const router = useRouter()

const text = ref('')
const error = ref('')
const loading = ref(false)
const sending = ref(false)
const bottom = ref(null)
let mounted = true

onMounted(async () => {
  if (!props.id) {
    chat.startNew()
    return
  }
  loading.value = true
  try {
    await chat.open(props.id)
  } catch (err) {
    error.value = err.response?.status === 404 ? '대화를 찾을 수 없어요.' : getErrorMessage(err)
  } finally {
    loading.value = false
  }
})
onUnmounted(() => {
  mounted = false
})

async function handleSend() {
  const message = text.value.trim()
  if (!message || sending.value || loading.value) return
  error.value = ''
  text.value = ''
  sending.value = true
  try {
    const id = await chat.send(message)
    // 새 대화의 첫 답변을 받으면 그 대화의 주소로 이동
    if (mounted && !props.id) router.replace({ name: 'chat', params: { id } })
  } catch (err) {
    error.value = getErrorMessage(err)
    text.value = message
  } finally {
    sending.value = false
  }
}

function handleEnter(event) {
  // 한글을 조합하는 중의 Enter는 글자 확정이므로 보내지 않음
  if (event.isComposing) return
  event.preventDefault()
  handleSend()
}

// 말풍선이 늘어나면 맨 아래로 이동
watch(
  () => [chat.messages.length, sending.value],
  async () => {
    await nextTick()
    bottom.value?.scrollIntoView({ block: 'end' })
  },
)
</script>

<template>
  <section class="chat">
    <div class="messages" role="log">
      <ChatBubble
        >안녕하세요! 금융 문자 지킴이 핀이예요. 받은 문자를 아래 칸에 붙여넣어 주세요.</ChatBubble
      >
      <p v-if="loading" class="notice">대화를 불러오는 중...</p>
      <ChatBubble
        v-for="message in chat.messages"
        :key="message.id"
        :mine="message.role === 'user'"
        >{{ message.content }}</ChatBubble
      >
      <ChatBubble v-if="sending">핀이가 확인하고 있어요. 잠시만 기다려 주세요...</ChatBubble>
    </div>

    <form class="composer" @submit.prevent="handleSend">
      <p v-if="error" class="error-text" role="alert">{{ error }}</p>
      <p class="warning">⚠ 비밀번호 · OTP · 인증번호는 입력하지 마세요</p>
      <div class="input-row">
        <textarea
          v-model="text"
          class="input"
          rows="2"
          aria-label="문자 또는 질문"
          placeholder="문자를 붙여넣거나 질문을 입력하세요"
          @keydown.enter.exact="handleEnter"
        />
        <button class="btn btn-primary" :disabled="sending || loading || !text.trim()">전송</button>
      </div>
      <small class="notice">전화번호 · 계좌번호 같은 개인정보는 자동으로 가려져요</small>
    </form>
    <div ref="bottom" />
  </section>
</template>

<style scoped>
.chat {
  display: flex;
  flex-direction: column;
  max-width: 880px;
  min-height: calc(100vh - 8rem);
  margin: 0 auto;
}
.messages {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 1rem;
  padding-bottom: 1.5rem;
}
/* 대화가 길어져도 입력칸은 항상 화면 아래에 */
.composer {
  position: sticky;
  bottom: 0;
  padding: 0.75rem 0;
  background: var(--color-bg);
}
.composer p {
  margin: 0 0 0.5rem;
}
.warning {
  padding: 0.5rem 1rem;
  border-radius: var(--radius);
  background: #fdecec;
  color: #c62828;
  font-weight: 700;
}
.input-row {
  display: flex;
  gap: 0.5rem;
}
.input {
  flex: 1;
  min-width: 0;
  resize: none;
}
.btn {
  flex-shrink: 0;
}
.notice {
  color: var(--color-muted);
}
</style>
