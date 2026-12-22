import { defineStore } from 'pinia'
import { ref, watch } from 'vue'
import api from '@/api'
import { useAuthStore } from '@/stores/auth'

// 서버가 AI 답변을 최대 60초 기다리므로 그보다 길게
const AI_TIMEOUT = 70000

const TITLE_LENGTH = 30 // 서버 제한은 100자
// 이메일과 긴 숫자(전화번호, 계좌번호). 서버의 masking.py와 같은 기준
const PERSONAL_INFO = /[\w.%+-]+@[\w-]+(?:\.[\w-]+)+|\+?\(?\d(?:[ .()-]{0,3}\d){5,}\)?/g

// 첫 메시지를 짧게 줄여 대화 제목으로 사용
function makeTitle(text) {
  const title = text
    .replace(/\[(?:web|국제|국외)발신\]/gi, '')
    .replace(/(?:https?:\/\/|www\.)\S+/gi, '')
    // 중간에서 잘리면 서버가 알아보지 못하므로 자르기 전에 먼저 가림
    .replace(PERSONAL_INFO, '[마스킹]')
    .replace(/\s+/g, ' ')
    .trim()
  if (!title) return '새로운 대화'
  return title.length > TITLE_LENGTH ? `${title.slice(0, TITLE_LENGTH).trim()}…` : title
}

export const useChatStore = defineStore('chat', () => {
  const auth = useAuthStore()

  const conversations = ref([]) // 사이드바 목록 [{ id, title, updated_at }]
  const currentId = ref(null) // 지금 열려 있는 대화 (새 대화는 null)
  const messages = ref([]) // 지금 열려 있는 대화의 말풍선 [{ id, role, content, analysis }]

  // 방금 주고받은 메시지의 시각 { id: 시각 }. 지난 대화와 구분해 새 말풍선에만 애니메이션을 줌
  const arrivedAt = ref({})

  // 화면이 다른 대화로 바뀔 때마다 1씩 증가. 새 대화끼리는 id가 없어 이 번호로 구분
  let viewId = 0

  async function fetchConversations() {
    const { data } = await api.get('chat/sessions/')
    conversations.value = data
  }

  function startNew() {
    viewId++
    currentId.value = null
    messages.value = []
  }

  async function fetchMessages(id) {
    const { data } = await api.get(`chat/sessions/${id}/`)
    // 불러오는 사이 다른 대화로 옮겼으면 무시
    if (currentId.value === id) messages.value = data.messages
  }

  async function open(id) {
    if (currentId.value === id && messages.value.length) return
    viewId++
    currentId.value = id
    messages.value = []
    await fetchMessages(id)
  }

  // 메시지를 보내고 대화 id를 돌려줌. 새 대화면 대화방부터 만듦
  // requestType: ANALYZE(문자 분석) 또는 QUESTION(대화)
  async function send(text, requestType) {
    const startedAt = currentId.value
    const startedView = viewId
    const pendingId = `pending-${Date.now()}`
    arrivedAt.value[pendingId] = Date.now()
    messages.value.push({ id: pendingId, role: 'user', content: text })

    let id = startedAt
    try {
      if (!id) id = (await api.post('chat/sessions/', { title: makeTitle(text) })).data.id
      const { data } = await api.post(
        `chat/sessions/${id}/messages/`,
        { message: text, request_type: requestType },
        { timeout: AI_TIMEOUT },
      )
      // 답변을 기다리는 사이 다른 대화로 옮겼으면 화면에 넣지 않음 (서버에는 저장됨)
      if (viewId === startedView || currentId.value === id) {
        currentId.value = id
        arrivedAt.value[data.assistant_message_id] = Date.now()
        messages.value.push({
          id: data.assistant_message_id,
          role: 'assistant',
          content: data.answer,
          analysis: data.analysis,
        })
        // 개인정보가 가려진 내용으로 다시 받아옴 (실패해도 답변은 이미 표시됨)
        await fetchMessages(id).catch(() => {})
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
    arrivedAt,
    fetchConversations,
    startNew,
    open,
    send,
    remove,
  }
})
