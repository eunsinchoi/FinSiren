<script setup>
import { useTemplateRef } from 'vue'

// '문자 넣기'를 누르면 뜨는 창. 전송에 실패하면 다시 열었을 때 남아 있도록 내용은 부모가 보관
const text = defineModel({ type: String, default: '' })
const emit = defineEmits(['submit'])
const dialog = useTemplateRef('dialog')

function open() {
  dialog.value.showModal()
}

function close() {
  dialog.value.close()
}

function handleSubmit() {
  if (!text.value.trim()) return
  close()
  emit('submit')
}

// 창 바깥(어두운 부분)을 누르면 닫음. 글자를 끌어 선택하다 바깥에서 놓은 경우는 제외
let pressedOutside = false

defineExpose({ open })
</script>

<template>
  <dialog
    ref="dialog"
    aria-labelledby="paste-title"
    @mousedown="pressedOutside = $event.target === dialog"
    @click="pressedOutside && $event.target === dialog && close()"
  >
    <form @submit.prevent="handleSubmit">
      <header>
        <h2 id="paste-title">받은 문자를 붙여넣으세요</h2>
        <button type="button" class="close" aria-label="닫기" @click="close">✕</button>
      </header>
      <textarea
        v-model="text"
        class="input"
        rows="5"
        autofocus
        aria-labelledby="paste-title"
        placeholder="여기를 길게 눌러 붙여넣기"
      />
      <button class="btn btn-primary" :disabled="!text.trim()">확인하기</button>
    </form>
  </dialog>
</template>

<style scoped>
dialog {
  width: min(30rem, calc(100vw - 2rem));
  padding: 0;
  border: none;
  border-radius: 16px;
  background: var(--color-surface);
  color: var(--color-text);
}
dialog::backdrop {
  background: rgb(31 41 55 / 50%);
}
form {
  display: grid;
  gap: 0.875rem;
  padding: 1.5rem;
}
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
h2 {
  margin: 0;
  font-size: 1.25rem;
}
.close {
  display: grid;
  flex-shrink: 0;
  place-items: center;
  width: 2.5rem;
  height: 2.5rem;
  margin: -0.5rem -0.5rem -0.5rem 0;
  padding: 0;
  border: none;
  border-radius: 8px;
  background: none;
  color: var(--color-muted);
}
.close:hover {
  background: var(--color-soft);
}
.input {
  resize: none;
}
.btn-primary {
  border-color: var(--accent);
  background: var(--accent);
}
</style>
