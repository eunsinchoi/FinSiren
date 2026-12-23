<script setup>
import { ref, useTemplateRef } from 'vue'
import { useRouter } from 'vue-router'
import api, { getErrorMessage } from '@/api'
import { useAuthStore } from '@/stores/auth'

const props = defineProps({ verificationToken: { type: String, required: true } })
const emit = defineEmits(['verification-failed'])

const auth = useAuthStore()
const router = useRouter()
const dialog = useTemplateRef('dialog')

const error = ref('')
const loading = ref(false)

function open() {
  error.value = ''
  dialog.value.showModal()
}

async function handleWithdraw() {
  error.value = ''
  loading.value = true
  try {
    await api.delete('accounts/me/', {
      headers: { 'X-Password-Verification': props.verificationToken },
      data: { confirm: true },
    })
    // 대화 기록은 로그아웃될 때 chat 스토어가 스스로 비움
    auth.logout()
    router.push({ name: 'home' })
  } catch (err) {
    if (err.response?.data?.error?.code?.startsWith('PASSWORD_VERIFICATION_')) {
      dialog.value.close()
      emit('verification-failed')
      return
    }
    error.value = getErrorMessage(err)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="withdraw">
    <button type="button" class="btn btn-danger" @click="open">회원탈퇴</button>

    <!-- 탈퇴 처리 중에는 Esc로 닫히지 않게 함 -->
    <dialog
      ref="dialog"
      aria-labelledby="withdraw-title"
      aria-describedby="withdraw-description"
      @cancel="loading && $event.preventDefault()"
    >
      <h2 id="withdraw-title">정말 탈퇴하시겠습니까?</h2>
      <p id="withdraw-description">
        대화 기록과 작성한 글, 댓글이 모두 삭제되며 되돌릴 수 없습니다.
      </p>
      <p v-if="error" class="error-text" role="alert">{{ error }}</p>
      <div class="actions">
        <button type="button" class="btn" autofocus :disabled="loading" @click="dialog.close()">
          취소
        </button>
        <button type="button" class="btn btn-danger" :disabled="loading" @click="handleWithdraw">
          {{ loading ? '처리 중...' : '탈퇴하기' }}
        </button>
      </div>
    </dialog>
  </div>
</template>

<style scoped>
.withdraw {
  max-width: 420px;
  margin: 1.5rem auto 0;
  text-align: right;
}
dialog {
  width: min(26rem, calc(100vw - 2rem));
  padding: 1.5rem;
  border: none;
  border-radius: 16px;
  background: var(--color-surface);
  color: var(--color-text);
  text-align: left;
}
dialog::backdrop {
  background: rgb(31 41 55 / 50%);
}
h2 {
  margin: 0;
  font-size: 1.25rem;
}
p {
  margin: 0.75rem 0 0;
}
.actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
  margin-top: 1.5rem;
}
.btn-danger {
  border-color: #c62828;
  background: #c62828;
  color: white;
}
</style>
