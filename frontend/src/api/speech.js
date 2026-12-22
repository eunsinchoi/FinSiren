import { ref } from 'vue'
import api from '@/api'
import { toSentences } from '@/utils/sentences'

// 핀이의 답변을 백엔드가 정한 목소리로 읽음. 실패하면 브라우저 기본 음성으로 대신 읽음
// 긴 글은 음성을 만들다 시간이 초과되므로 짧게 나눠 받아 이어서 재생
// (새 대화의 첫 답변 뒤 화면을 다시 그려도 끊기지 않게 컴포넌트 밖에서 재생)
const TTS_TIMEOUT = 10000 // 한 번에 보통 2초 안팎
const MAX_LENGTH = 45 // 50자를 넘으면 GMS가 응답하지 않는 경우가 있어 여유를 둠
const MIN_LENGTH = 12 // 나눈 조각이 이보다 짧아지지 않게 함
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

// 숫자가 작을수록 끊어 읽기 자연스러운 곳. word는 끊는 자리 바로 앞 낱말
const CLAUSE_END =
  /(?:(?<![신광사경보최참])고|며|(?<!화)면|면서|[아어해여]서|니까|[으하되]니|지만|는데|거나|므로|도록|다가)$/
const PHRASE_END = /(?:에서|에게|으로|부터|까지|때|후|전|등|등을)$/
function breakCost(word) {
  if (/[,;:]$/.test(word)) return 0
  if (CLAUSE_END.test(word)) return 0.15
  if (PHRASE_END.test(word)) return 0.4
  return 1 // '주의가 / 필요합니다'처럼 이어 읽어야 하는 곳일 수 있어 되도록 피함
}

// 긴 문장을 절이나 구절 경계에서 둘로 나누고, 그래도 길면 되풀이
// 가운데에 가까운 경계를 골라 끝에 짧은 조각이 남지 않게 함
function splitLong(text) {
  if (text.length <= MAX_LENGTH) return [text]
  let best = null
  for (const { index } of text.matchAll(/ /g)) {
    const rest = text.length - index - 1
    if (index < MIN_LENGTH || rest < MIN_LENGTH) continue
    const word = text.slice(text.lastIndexOf(' ', index - 1) + 1, index)
    const cost = breakCost(word) + Math.abs(index - rest) / text.length
    if (!best || cost < best.cost) best = { index, cost }
  }
  if (!best) return [text]
  return [...splitLong(text.slice(0, best.index)), ...splitLong(text.slice(best.index + 1))]
}

// 문장 단위로 읽고, 너무 긴 문장만 더 나눔
function toChunks(content) {
  return toSentences(content.replaceAll('**', '')).flatMap((sentence) =>
    splitLong(sentence.trim().replace(/\s+/g, ' ')),
  )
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
