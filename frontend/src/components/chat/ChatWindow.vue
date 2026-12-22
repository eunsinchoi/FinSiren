<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { getErrorMessage } from '@/api'
import { preparing, speak, stopSpeaking } from '@/api/speech'
import { useChatStore } from '@/stores/chat'
import { toSentences } from '@/utils/sentences'
import AnalysisCard from './AnalysisCard.vue'
import ChatBubble from './ChatBubble.vue'
import PasteDialog from './PasteDialog.vue'

// id가 없으면 새 대화. voice(대화 모드)는 답변을 소리로 읽어주고, text(채팅 모드)는 글자로만
const props = defineProps({
  id: { type: Number, default: null },
  mode: { type: String, default: 'text' },
})
const isVoice = computed(() => props.mode === 'voice')
const voiceOnly = computed(() => isVoice.value && canListen)

// 대화 중에도 모드를 바꿀 수 있음. 주소의 mode만 바꾸므로 대화 내용은 그대로
function switchMode(mode) {
  if (mode === props.mode) return
  router.replace({ query: { ...router.currentRoute.value.query, mode } })
}
// 채팅 모드로 바꾸면 읽던 답변과 듣던 음성을 멈춤
watch(isVoice, (voice) => {
  if (voice) return
  stopSpeaking()
  recognition?.abort()
})

const chat = useChatStore()
const router = useRouter()

// 서버는 지난 대화의 분석 결과를 사용자 메시지에 붙여 주므로, 바로 뒤의 핀이 답변으로 옮김
// 문자가 아니어서 판단할 수 없었던 경우(unknown)는 카드 대신 일반 말풍선으로 보여줌
const bubbles = computed(() =>
  chat.messages.map((message, index) => {
    if (message.role !== 'assistant') return { ...message, analysis: null }
    const analysis = message.analysis ?? chat.messages[index - 1]?.analysis
    const judged = ['high', 'medium', 'low'].includes(analysis?.risk_level)
    return { ...message, analysis: judged ? analysis : null }
  }),
)

// 굵게 보여줄 내용: AI가 **로 감싼 부분, 하지 말라는 행동, 지급정지, 신고 전화번호
const IMPORTANT =
  /(\*\*.+?\*\*|(?:[가-힣]+[을를도] )?[가-힣]+지 (?:마세요|마시고|말고|않는 것이 안전[가-힣]*)|지급\s?정지|\b(?:112|118|1332|1394)\b번?)/

// 괄호로 묶은 정규식으로 나누면 홀수 번째가 강조할 부분
function toParts(line) {
  return line
    .split(IMPORTANT)
    .map((part, index) => ({ text: part.replaceAll('**', ''), bold: index % 2 === 1 }))
}

const text = ref('')
const pasted = ref('') // '문자 넣기' 창에 붙여넣은 문자
const pasteDialog = ref(null)
const error = ref('')
const loading = ref(false)
const sending = ref(false)
const bottom = ref(null)
let mounted = true

// 새 대화를 열면 핀이가 입력하는 듯 점을 보여준 뒤 인사함 (지난 대화와 움직임 줄이기 설정에서는 생략)
const isNew = !props.id
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
const greeted = ref(!isNew || reduceMotion)
const greetTimer = greeted.value ? null : setTimeout(() => (greeted.value = true), 1000)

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
  clearTimeout(greetTimer)
  // 새 대화가 자기 주소로 옮겨갈 때는 읽던 답변을 끊지 않음
  const { name, params } = router.currentRoute.value
  if (name !== 'chat' || Number(params.id) !== chat.currentId) {
    stopSpeaking()
  }
  recognition?.abort()
})

// 대화 모드: 말하기 버튼만으로 질문. 말을 마치면 바로 보냄
// (음성 인식을 지원하지 않는 브라우저에서는 글자 입력칸을 대신 보여줌)
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
const canListen = Boolean(SpeechRecognition)
const listening = ref(false)
let recognition = null

// 음성 인식 오류별 안내. 여기 없는 오류는 원인을 찾을 수 있게 코드를 함께 보여줌
const LISTEN_ERRORS = {
  'no-speech': '말씀을 알아듣지 못했어요. 버튼을 다시 눌러 말해 주세요.',
  'not-allowed': '마이크 사용을 허용해 주세요.',
  'audio-capture': '마이크를 찾을 수 없어요. 마이크가 연결되어 있는지 확인해 주세요.',
  network: '음성 인식 서비스에 연결할 수 없어요. 인터넷 연결을 확인하거나 크롬에서 열어 주세요.',
  'service-not-allowed': '이 브라우저에서는 음성 인식을 쓸 수 없어요. 크롬에서 열어 주세요.',
}

// 말이 이만큼 멈추면 브라우저가 끝을 판단할 때까지 기다리지 않고 바로 보냄
const SILENCE_TIME = 1200
let silenceTimer = null

function toggleListen() {
  if (listening.value) {
    recognition?.stop()
    return
  }
  if (sending.value || loading.value) return
  stopSpeaking() // 읽던 답변을 멈춰 핀이의 목소리가 마이크에 섞이지 않게 함
  error.value = ''
  text.value = ''
  recognition = new SpeechRecognition()
  recognition.lang = 'ko-KR'
  recognition.interimResults = true // 말하는 동안에도 인식한 글자를 바로 보여줌
  recognition.onresult = (event) => {
    clearTimeout(silenceTimer)
    silenceTimer = setTimeout(() => recognition.stop(), SILENCE_TIME)
    text.value = Array.from(event.results, (result) => result[0].transcript).join(' ')
  }
  recognition.onerror = (event) => {
    if (event.error === 'aborted') return // 모드를 바꾸거나 화면을 떠나 직접 멈춘 경우
    error.value =
      LISTEN_ERRORS[event.error] ?? `음성 인식을 시작하지 못했어요. (오류: ${event.error})`
  }
  recognition.onend = () => {
    clearTimeout(silenceTimer)
    listening.value = false
    // 모드를 바꾸거나 화면을 떠나 멈춘 경우에는 보내지 않음
    if (mounted && isVoice.value) handleSend()
    else text.value = ''
  }
  listening.value = true
  recognition.start()
}

// '문자 넣기'만 문자 분석으로 보내고, 말하기와 채팅 입력은 핀이와의 대화로 보냄
const handlePaste = () => sendFrom(pasted, 'ANALYZE')
const handleSend = () => sendFrom(text, 'QUESTION')

// 입력칸(source)을 비우고 보냄. 실패하면 다시 쓰지 않아도 되게 내용을 되돌림
async function sendFrom(source, requestType) {
  const message = source.value.trim()
  if (!message || sending.value || loading.value) return
  error.value = ''
  source.value = ''
  sending.value = true
  try {
    const id = await chat.send(message, requestType)
    if (mounted && isVoice.value)
      speak(chat.messages.findLast((m) => m.role === 'assistant')?.content)
    // 새 대화의 첫 답변을 받으면 그 대화의 주소로 이동 (모드는 그대로 유지)
    if (mounted && !props.id) {
      router.replace({ name: 'chat', params: { id }, query: { mode: props.mode } })
    }
  } catch (err) {
    error.value = getErrorMessage(err)
    source.value = message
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

// 새 말풍선이 톡 나타나는 애니메이션. 값은 메시지가 생긴 시각이고, 없으면 재생하지 않음
// (첫 답변 뒤 주소가 바뀌어 화면을 다시 그려도 처음부터가 아니라 이어서 재생)
const POP_TIME = 350
const vPop = {
  mounted(el, { value }) {
    const elapsed = Date.now() - value
    if (!value || reduceMotion || elapsed >= POP_TIME) return
    el.animate(
      [
        { opacity: 0, transform: 'translateY(0.5rem) scale(0.9)' },
        { opacity: 1, transform: 'scale(1.03)', offset: 0.6 },
        { opacity: 1, transform: 'none' },
      ],
      { duration: POP_TIME, easing: 'ease-out' },
    ).currentTime = elapsed
  },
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
  <section class="chat" :class="mode">
    <header class="mode-bar">
      <span class="mode-name">{{ isVoice ? '소리 내어 답해요' : '글자로만 답해요' }}</span>
      <div class="mode-toggle" role="group" aria-label="모드 선택">
        <button
          type="button"
          :class="{ active: isVoice }"
          :aria-pressed="isVoice"
          @click="switchMode('voice')"
        >
          대화 모드
        </button>
        <button
          type="button"
          :class="{ active: !isVoice }"
          :aria-pressed="!isVoice"
          @click="switchMode('text')"
        >
          채팅 모드
        </button>
      </div>
    </header>

    <div class="messages" role="log">
      <ChatBubble v-if="!greeted" key="typing" v-pop="Date.now()"
        ><span class="typing" aria-label="핀이가 입력하는 중"><i /><i /><i /></span
      ></ChatBubble>
      <ChatBubble v-else key="greeting" v-pop="isNew && Date.now()"
        >안녕하세요! 금융 문자 지킴이 핀이예요.<br />아래 문자 넣기를 눌러 받은 문자를
        보여주세요.</ChatBubble
      >
      <p v-if="loading" class="notice">대화를 불러오는 중...</p>
      <ChatBubble
        v-for="message in bubbles"
        :key="message.id"
        v-pop="chat.arrivedAt[message.id]"
        :mine="message.role === 'user'"
        :card="Boolean(message.analysis)"
        ><AnalysisCard v-if="message.analysis" :analysis="message.analysis" /><template
          v-else-if="message.role === 'assistant'"
          ><span v-for="(line, index) in toSentences(message.content)" :key="index" class="line"
            ><component
              :is="part.bold ? 'strong' : 'span'"
              v-for="(part, partIndex) in toParts(line)"
              :key="partIndex"
              >{{ part.text }}</component
            ></span
          ></template
        ><template v-else>{{ message.content }}</template
        ><button
          v-if="isVoice && message.role === 'assistant'"
          type="button"
          class="replay"
          @click="speak(message.content)"
        >
          {{ preparing === message.content ? '음성 준비 중…' : '🔊 다시 듣기' }}
        </button></ChatBubble
      >
      <ChatBubble v-if="sending" v-pop="Date.now()"
        >핀이가 확인하고 있어요. 잠시만 기다려 주세요
        <span class="typing" aria-hidden="true"><i /><i /><i /></span
      ></ChatBubble>
    </div>

    <form class="composer" @submit.prevent="handleSend">
      <p v-if="error" class="error-text" role="alert">{{ error }}</p>
      <p class="warning">
        ⚠ 비밀번호 · OTP · 인증번호는 {{ voiceOnly ? '말하지' : '입력하지' }} 마세요
      </p>

      <!-- 대화 모드: 문자 넣기와 말하기 -->
      <div v-if="voiceOnly" class="voice-row">
        <button
          type="button"
          class="round paste"
          :disabled="listening || sending || loading"
          @click="pasteDialog.open()"
        >
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 4h16v12H9l-5 4zM8 8.5h8M8 12h5" />
          </svg>
          문자 넣기
        </button>
        <button
          type="button"
          class="round mic"
          :class="{ listening }"
          :aria-pressed="listening"
          :disabled="sending || loading"
          @click="toggleListen"
        >
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
            <path
              d="M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"
            />
          </svg>
          {{ listening ? '듣는 중… (누르면 끝)' : sending ? '핀이가 확인 중…' : '말하기' }}
        </button>
        <p v-if="listening && text" class="heard">"{{ text }}"</p>
      </div>

      <div v-else class="input-row">
        <button
          type="button"
          class="btn btn-primary paste"
          :disabled="sending || loading"
          @click="pasteDialog.open()"
        >
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 4h16v12H9l-5 4zM8 8.5h8M8 12h5" />
          </svg>
          문자 넣기
        </button>
        <textarea
          v-model="text"
          class="input"
          rows="1"
          aria-label="질문"
          placeholder="궁금한 점을 입력하세요"
          @keydown.enter.exact="handleEnter"
        />
        <button class="btn send" :disabled="sending || loading || !text.trim()">전송</button>
      </div>
      <small v-if="isVoice && !canListen" class="notice">
        이 브라우저는 음성 인식을 지원하지 않아 글자로 질문해 주세요. 답변은 소리로 읽어드려요.<br />
      </small>
      <small class="notice">전화번호 · 계좌번호 같은 개인정보는 자동으로 가려져요</small>
    </form>
    <PasteDialog ref="pasteDialog" v-model="pasted" @submit="handlePaste" />
    <div ref="bottom" />
  </section>
</template>

<style scoped>
.chat {
  /* 채팅 모드는 파란색 */
  --chat-bg: #f0f5ff;
  --bubble-bg: #dbe7ff;
  --accent: var(--color-primary);
  --bubble-mine: var(--accent);
  --mode-bg: #dbe7ff;
  --mode-text: var(--color-primary);

  display: flex;
  flex-direction: column;
  max-width: 880px;
  min-height: calc(100vh - 8rem);
  margin: 0 auto;
  padding: 1rem 1.25rem 0;
  border-radius: 20px;
  background: var(--chat-bg);
  transition: background 0.2s;
}
/* 대화 모드는 모드 선택 화면과 같은 민트색 */
.chat.voice {
  --chat-bg: #f0faf6;
  --bubble-bg: #d5f1e6;
  --accent: #118062;
  --mode-bg: #d5f1e6;
  --mode-text: var(--accent);
}
.mode-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 1rem;
  padding: 0.5rem 1rem;
  border-radius: var(--radius);
  background: var(--mode-bg);
}
.mode-name {
  color: var(--mode-text);
  font-weight: 700;
}
/* 두 모드 중 하나를 고르는 토글 */
.mode-toggle {
  display: flex;
  padding: 0.2rem;
  border-radius: 999px;
  background: var(--color-surface);
}
.mode-toggle button {
  padding: 0.3rem 0.9rem;
  border: none;
  border-radius: 999px;
  background: none;
  color: var(--color-muted);
  font-size: 0.875rem;
  font-weight: 600;
  transition:
    background 0.15s,
    color 0.15s;
}
.mode-toggle button:hover {
  color: var(--mode-text);
}
.mode-toggle button.active {
  background: var(--bubble-mine);
  color: white;
}
.line {
  display: block;
}
.line + .line {
  margin-top: 0.5rem;
}
.replay {
  display: block;
  white-space: normal;
  margin-top: 0.5rem;
  padding: 0.2rem 0.6rem;
  border: 1px solid var(--accent);
  border-radius: 999px;
  background: white;
  color: var(--accent);
  font-size: 0.8rem;
}
.icon {
  flex-shrink: 0;
  width: 1.25em;
  height: 1.25em;
  fill: none;
  stroke: currentColor;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 1.8;
}
.paste,
.mic {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
}
.voice-row {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.75rem;
  margin-bottom: 0.5rem;
}
.round {
  flex: 0 1 15rem;
  padding: 1rem 1.25rem;
  border: 2px solid var(--accent);
  border-radius: 999px;
  background: white;
  color: var(--accent);
  font-size: 1.25rem;
  font-weight: 700;
  transition:
    background 0.15s,
    box-shadow 0.15s;
}
.round.paste {
  background: var(--accent);
  color: white;
}
.round:hover:not(:disabled) {
  box-shadow: 0 8px 20px rgb(17 128 98 / 25%);
}
.mic.listening {
  background: var(--accent);
  color: white;
  animation: pulse 1.2s ease-out infinite;
}
.round:disabled {
  opacity: 0.6;
}
.heard {
  flex-basis: 100%;
  color: var(--color-muted);
  text-align: center;
}
@keyframes pulse {
  from {
    box-shadow: 0 0 0 0 rgb(17 128 98 / 45%);
  }
  to {
    box-shadow: 0 0 0 14px rgb(17 128 98 / 0%);
  }
}
@media (prefers-reduced-motion: reduce) {
  .mic.listening {
    animation: none;
  }
}
.voice .btn-primary {
  border-color: var(--accent);
  background: var(--accent);
}
.send {
  border-color: var(--accent);
  color: var(--accent);
}
.messages {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 1rem;
  padding-bottom: 1.5rem;
}
/* 핀이가 입력하는 중을 나타내는 점 세 개 */
.typing {
  display: inline-flex;
  gap: 0.3rem;
}
.typing i {
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 50%;
  background: var(--mode-text);
  animation: bounce 0.8s ease-in-out infinite;
}
.typing i:nth-child(2) {
  animation-delay: 0.12s;
}
.typing i:nth-child(3) {
  animation-delay: 0.24s;
}
@keyframes bounce {
  0%,
  60%,
  100% {
    opacity: 0.4;
  }
  30% {
    opacity: 1;
    transform: translateY(-0.3rem);
  }
}
@media (prefers-reduced-motion: reduce) {
  .typing i {
    animation: none;
  }
}
/* 대화가 길어져도 입력칸은 항상 화면 아래에 */
.composer {
  position: sticky;
  bottom: 0;
  padding: 0.75rem 0;
  background: var(--chat-bg);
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
/* 좁은 화면에서는 문자 넣기를 윗줄에 넓게 */
@media (max-width: 600px) {
  .input-row {
    flex-wrap: wrap;
  }
  .input-row .paste {
    flex-basis: 100%;
  }
}
</style>
