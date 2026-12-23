<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { getErrorMessage } from '@/api'
import AuthForm from '@/components/auth/AuthForm.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const username = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function handleLogin() {
  error.value = ''
  loading.value = true
  try {
    const { data } = await api.post('accounts/login/', {
      username: username.value,
      password: password.value,
    })
    auth.setTokens(data.access, data.refresh)
    auth.setUser(data.user)
    router.push(route.query.redirect || '/')
  } catch (err) {
    error.value =
      err.response?.status === 401 ? '아이디 또는 비밀번호가 맞지 않아요.' : getErrorMessage(err)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthForm
    title="로그인"
    submit-label="로그인"
    :error="error"
    :loading="loading"
    @submit="handleLogin"
  >
    <p v-if="route.query.joined">가입이 완료됐어요. 로그인해 주세요.</p>
    <p v-if="route.query.passwordChanged">비밀번호를 바꿨어요. 새 비밀번호로 로그인해 주세요.</p>
    <label>
      아이디
      <input v-model="username" class="input" autocomplete="username" required />
    </label>
    <label>
      비밀번호
      <input
        v-model="password"
        class="input"
        type="password"
        autocomplete="current-password"
        required
      />
    </label>

    <template #footer>
      <RouterLink :to="{ name: 'signup' }">계정이 없으신가요? 회원가입 →</RouterLink>
    </template>
  </AuthForm>
</template>
