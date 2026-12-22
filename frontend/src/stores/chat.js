import { defineStore } from 'pinia'
import { ref, watch } from 'vue'
import api from '@/api'
import { useAuthStore } from '@/stores/auth'

// 서버가 AI 답변을 최대 60초 기다리므로 그보다 길게
const AI_TIMEOUT = 70000

// 첫 메시지를 대화 제목으로 사용 (서버 제한 100자, 개인정보는 서버가 가림)
function makeTitle(text) {
  const title = text.replace(/\s+/g, ' ')
  if (title.length <= 100) return title
  // 전화번호 중간에서 잘리면 서버가 알아보지 못하므로 끝에 걸린 숫자는 버림
  return title.slice(0, 100).replace(/[\d -]+$/, '') || '새로운 대화'
}

export const useChatStore = defineStore('chat', () => {
  const auth = useAuthStore()

  const conversations = ref([]) // 사이드바 목록 [{ id, title, updated_at }]
  const currentId = ref(null) // 지금 열려 있는 대화 (새 대화는 null)
  const messages = ref([]) // 지금 열려 있는 대화의 말풍선 [{ id, role, content, analysis }]

  // 화면이 다른 대화로 바뀔 때마다 1씩 증가. 새 대화끼리는 id가 없어 이 번호로 구분
  let viewId = 0
  const replyMode = ref('CHAT')
  const audioUrl = ref('')
  const audioError = ref('')
  let speechRequest

  function clearSpeech() {
    speechRequest?.abort()
    speechRequest = null
    if (audioUrl.value) URL.revokeObjectURL(audioUrl.value)
    audioUrl.value = ''
    audioError.value = ''
  }

  async function speak(answer, view) {
    clearSpeech()
    const pending = new AbortController()
    speechRequest = pending
    try {
      const { data } = await api.post(
        'voice/tts/',
        { text: answer },
        {
          responseType: 'blob',
          timeout: 65000,
          signal: pending.signal,
        },
      )
      if (!pending.signal.aborted && viewId === view && replyMode.value === 'VOICE') {
        audioUrl.value = URL.createObjectURL(data)
      }
    } catch {
      if (!pending.signal.aborted && viewId === view) {
        audioError.value = '음성 답변을 재생할 수 없어요. 화면에서 답변을 확인해 주세요.'
      }
    } finally {
      if (speechRequest === pending) speechRequest = null
    }
  }

  async function setReplyMode(mode) {
    const id = currentId.value
    const view = viewId
    if (id) await api.patch(`conversations/${id}/`, { reply_mode: mode })
    if (viewId !== view) return
    replyMode.value = mode
    if (mode === 'CHAT') clearSpeech()
  }

  async function fetchConversations() {
    const { data } = await api.get('chat/sessions/')
    conversations.value = data
  }

  function startNew() {
    viewId++
    clearSpeech()
    replyMode.value = 'CHAT'
    currentId.value = null
    messages.value = []
  }

  async function fetchMessages(id) {
    const { data } = await api.get(`chat/sessions/${id}/`)
    // 불러오는 사이 다른 대화로 옮겼으면 무시
    if (currentId.value === id) {
      messages.value = data.messages
      replyMode.value = data.reply_mode ?? 'CHAT'
    }
  }

  async function open(id) {
    if (currentId.value === id && messages.value.length) return
    viewId++
    clearSpeech()
    replyMode.value = 'CHAT'
    currentId.value = id
    messages.value = []
    await fetchMessages(id)
  }

  // 메시지를 보내고 대화 id를 돌려줌. 새 대화면 대화방부터 만듦
  async function send(text, { inputMode = 'TEXT', requestType = 'ANALYZE' } = {}) {
    const startedAt = currentId.value
    const startedView = viewId
    const answerMode = replyMode.value
    const pendingId = `pending-${Date.now()}`
    messages.value.push({ id: pendingId, role: 'user', content: text })

    let id = startedAt
    try {
      if (!id) {
        const { data } = await api.post('chat/sessions/', {
          title: makeTitle(text),
          reply_mode: answerMode,
        })
        id = data.id
      }
      const { data } = await api.post(
        `chat/sessions/${id}/messages/`,
        { message: text, input_mode: inputMode, request_type: requestType },
        { timeout: AI_TIMEOUT },
      )
      // 답변을 기다리는 사이 다른 대화로 옮겼으면 화면에 넣지 않음 (서버에는 저장됨)
      if (viewId === startedView || currentId.value === id) {
        currentId.value = id
        messages.value = messages.value.map((item) =>
          item.id === pendingId
            ? { ...item, id: data.user_message_id, analysis: data.analysis, input_mode: inputMode }
            : item,
        )
        messages.value.push({
          id: data.assistant_message_id,
          role: 'assistant',
          content: data.answer,
          sources: data.sources,
        })
        // 개인정보가 가려진 내용으로 다시 받아옴 (실패해도 답변은 이미 표시됨)
        await fetchMessages(id).catch(() => {})
        if (viewId === startedView && answerMode === 'VOICE' && replyMode.value === 'VOICE') {
          void speak(data.answer, startedView)
        }
      }
    } catch (error) {
      messages.value = messages.value.filter((message) => message.id !== pendingId)
      // 방금 만든 빈 대화가 기록에 남지 않게 정리
      if (!startedAt && id) await api.delete(`chat/sessions/${id}/`).catch(() => {})
      throw error
    }
    fetchConversations().catch(() => {})
    return id
  }

  async function remove(id) {
    try {
      await api.delete(`chat/sessions/${id}/`)
    } catch (error) {
      // 다른 곳에서 이미 지운 대화면 목록에서만 빼면 됨
      if (error.response?.status !== 404) throw error
    }
    conversations.value = conversations.value.filter((item) => item.id !== id)
    if (currentId.value === id) startNew()
  }

  // 로그아웃하면 다음 사용자에게 대화가 보이지 않게 비움
  watch(
    () => auth.isLoggedIn,
    (loggedIn) => {
      if (loggedIn) return
      conversations.value = []
      startNew()
    },
  )

  return {
    conversations,
    currentId,
    messages,
    replyMode,
    audioUrl,
    audioError,
    fetchConversations,
    startNew,
    open,
    send,
    remove,
    setReplyMode,
  }
})
