<script setup>
import { ref } from 'vue'
import api, { getErrorMessage } from '@/api'
import AuthForm from '@/components/auth/AuthForm.vue'

defineProps({ notice: { type: String, default: '' } })
const emit = defineEmits(['verified'])

const password = ref('')
const error = ref('')
const loading = ref(false)

async function handleSubmit() {
  error.value = ''
  loading.value = true
  try {
    const { data } = await api.post('accounts/password/verify/', { password: password.value })
    emit('verified', data.verification_token)
  } catch (err) {
    if (err.response?.data?.error?.code === 'INVALID_PASSWORD') {
      error.value = '비밀번호가 맞지 않아요.'
    } else if (err.response?.status === 429) {
      error.value = '여러 번 시도했어요. 1분 뒤에 다시 시도해 주세요.'
    } else {
      error.value = getErrorMessage(err)
    }
  } finally {
    password.value = ''
    loading.value = false
  }
}
</script>

<template>
  <AuthForm
    title="비밀번호 확인"
    submit-label="확인"
    :error="error"
    :loading="loading"
    @submit="handleSubmit"
  >
    <p>{{ notice || '회원정보를 보호하기 위해 비밀번호를 한 번 더 입력해 주세요.' }}</p>
    <label>
      현재 비밀번호
      <input
        v-model="password"
        class="input"
        type="password"
        autocomplete="current-password"
        required
      />
    </label>
  </AuthForm>
</template>
