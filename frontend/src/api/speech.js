import { ref } from 'vue'
import api from '@/api'
import { toSentences } from '@/utils/sentences'

// 핀이의 답변을 백엔드가 정한 목소리로 읽음. 실패하면 브라우저 기본 음성으로 대신 읽음
// 긴 글은 음성을 만들다 시간이 초과되므로 짧게 나눠 받아 이어서 재생
// (새 대화의 첫 답변 뒤 화면을 다시 그려도 끊기지 않게 컴포넌트 밖에서 재생)
const TTS_TIMEOUT = 10000 // 한 번에 보통 2초 안팎
const MAX_LENGTH = 45 // 60자가 넘으면 GMS가 응답하지 않는 경우가 많음
const MAX_CACHED = 30

export const preparing = ref('') // 첫 음성을 받아오는 중인 답변

const cache = new Map() // 나눈 글 → 음성 주소. '다시 듣기'에서 새로 만들지 않음
const audio = new Audio()
let current = null // 지금 읽는 답변의 AbortController

export function stopSpeaking() {
  current?.abort()
  current = null
  preparing.value = ''
  audio.pause()
  window.speechSynthesis?.cancel()
}

// 문장마다 나누고, 긴 문장은 쉼표나 띄어쓰기에서 한 번 더 나눔
function toChunks(content) {
  return toSentences(content.replaceAll('**', '')).flatMap((sentence) => {
    const chunks = ['']
    for (const word of sentence.trim().split(/\s+/)) {
      const last = chunks.at(-1)
      const full = last.length + word.length + 1 > MAX_LENGTH
      const pause = last.endsWith(',') && last.length >= MAX_LENGTH / 2
      if (last && (full || pause)) chunks.push(word)
      else chunks[chunks.length - 1] = last ? `${last} ${word}` : word
    }
    return chunks
  })
}

async function fetchVoice(text, signal) {
  if (cache.has(text)) return cache.get(text)
  const { data } = await api.post(
    'voice/tts/',
    { text, language: 'ko' },
    { responseType: 'blob', timeout: TTS_TIMEOUT, signal },
  )
  const url = URL.createObjectURL(data)
  cache.set(text, url)
  if (cache.size > MAX_CACHED) {
    const [oldest, oldUrl] = cache.entries().next().value
    URL.revokeObjectURL(oldUrl)
    cache.delete(oldest)
  }
  return url
}

// 한 조각을 끝까지 재생. 중간에 멈추면 바로 끝남
function play(url, signal) {
  return new Promise((resolve, reject) => {
    signal.addEventListener('abort', resolve, { once: true })
    audio.onended = resolve
    audio.onerror = reject
    audio.src = url
    audio.play().catch(reject)
  })
}

export async function speak(content) {
  stopSpeaking()
  if (!content) return
  const lines = toChunks(content)
  const controller = new AbortController()
  const { signal } = controller
  current = controller
  preparing.value = content

  const load = (index) => {
    const voice = fetchVoice(lines[index], signal)
    voice.catch(() => {}) // 미리 받다 실패하면 그 부분을 읽을 차례에 처리
    return voice
  }

  let index = 0
  try {
    let next = load(0)
    for (; index < lines.length; index++) {
      const url = await next
      if (signal.aborted) return
      preparing.value = ''
      // 읽는 동안 다음 부분을 미리 받아 끊김을 줄임
      if (index + 1 < lines.length) next = load(index + 1)
      await play(url, signal)
      if (signal.aborted) return
    }
  } catch {
    if (signal.aborted) return
    preparing.value = ''
    speakWithBrowser(lines.slice(index).join(' '))
  }
}

function speakWithBrowser(text) {
  if (!window.speechSynthesis) return
  const utterance = new SpeechSynthesisUtterance(text)
  utterance.lang = 'ko-KR'
  window.speechSynthesis.speak(utterance)
}
