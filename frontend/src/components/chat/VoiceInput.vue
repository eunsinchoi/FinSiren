<script setup>
import { onBeforeUnmount, ref } from 'vue'
import api, { getErrorMessage } from '@/api'

defineProps({ disabled: Boolean })
const emit = defineEmits(['transcript', 'error'])
const recording = ref(false)
const processing = ref(false)
const starting = ref(false)

let recorder
let stream
let timer
let alive = true
let controller

function releaseMicrophone() {
  clearTimeout(timer)
  stream?.getTracks().forEach((track) => track.stop())
  stream = undefined
}

async function transcribe(chunks, type) {
  if (!alive) return
  if (!chunks.length) {
    emit('error', '녹음된 음성이 없어요. 다시 녹음해 주세요.')
    return
  }
  const audio = new Blob(chunks, { type })
  const extension = type.includes('mp4') ? 'm4a' : type.includes('ogg') ? 'ogg' : 'webm'
  const form = new FormData()
  form.append('audio', audio, `recording.${extension}`)
  processing.value = true
  controller = new AbortController()
  try {
    const { data } = await api.post('voice/stt/', form, {
      timeout: 65000,
      signal: controller.signal,
    })
    if (!alive) return
    if (data.text?.trim()) emit('transcript', data.text.trim())
    else emit('error', '음성을 알아듣지 못했어요. 다시 말씀해 주세요.')
  } catch (error) {
    if (alive) emit('error', getErrorMessage(error))
  } finally {
    processing.value = false
  }
}

async function toggleRecording() {
  if (recording.value) {
    if (recorder.state === 'recording') recorder.stop()
    return
  }
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
    emit(
      'error',
      '이 브라우저에서 녹음할 수 없어요. HTTPS 또는 localhost를 사용하거나 글자로 입력하세요.',
    )
    return
  }
  starting.value = true
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    if (!alive) {
      releaseMicrophone()
      return
    }
    const mimeType = ['audio/webm', 'audio/mp4', 'audio/ogg'].find((type) =>
      MediaRecorder.isTypeSupported(type),
    )
    const activeRecorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined)
    recorder = activeRecorder
    const chunks = []
    let failed = false
    activeRecorder.ondataavailable = ({ data }) => {
      if (data.size) chunks.push(data)
    }
    activeRecorder.onerror = () => {
      failed = true
      recording.value = false
      releaseMicrophone()
      if (alive) emit('error', '녹음 중 문제가 생겼어요. 다시 시도해 주세요.')
    }
    activeRecorder.onstop = () => {
      recording.value = false
      releaseMicrophone()
      if (!failed)
        void transcribe(chunks, activeRecorder.mimeType || chunks[0]?.type || 'audio/webm')
    }
    activeRecorder.start()
    recording.value = true
    timer = setTimeout(() => {
      if (activeRecorder.state === 'recording') activeRecorder.stop()
    }, 60000)
  } catch {
    releaseMicrophone()
    if (alive) emit('error', '마이크 권한과 연결 상태를 확인해 주세요.')
  } finally {
    starting.value = false
  }
}

onBeforeUnmount(() => {
  alive = false
  controller?.abort()
  if (recorder?.state === 'recording') recorder.stop()
  releaseMicrophone()
})
</script>

<template>
  <button
    type="button"
    class="btn"
    :disabled="starting || processing || (disabled && !recording)"
    :aria-pressed="recording"
    @click="toggleRecording"
  >
    {{ recording ? '녹음 끝내기' : processing ? '음성 변환 중' : '마이크' }}
  </button>
</template>
