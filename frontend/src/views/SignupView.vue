<script setup>
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import api, { getErrorMessage } from '@/api'
import AgeGroupSelect from '@/components/auth/AgeGroupSelect.vue'
import AuthForm from '@/components/auth/AuthForm.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

const form = reactive({ username: '', email: '', password: '', password_confirm: '', nickname: '' })
const passwordRules = computed(() => [
  { label: '8자 이상', ok: form.password.length >= 8 },
  {
    label: '영문 + 숫자 조합',
    ok: /[a-zA-Z]/.test(form.password) && /[0-9]/.test(form.password),
  },
])
const ageGroup = ref('')
const error = ref('')
const loading = ref(false)

// 서버 에러 앞에 붙는 영어 필드명을 한글로 변경
const FIELD_NAMES = { username: '아이디', email: '이메일', password: '비밀번호' }
function toKorean(message) {
  return message.replace(/^(username|email|password) /, (_, field) => `${FIELD_NAMES[field]}: `)
}

// 서버가 비밀번호를 거절한 이유별 안내 문구
const PASSWORD_ERRORS = {
  PASSWORD_TOO_SIMILAR: '비밀번호가 아이디나 이메일과 비슷해요. 다른 비밀번호를 써 주세요.',
  PASSWORD_TOO_COMMON: '너무 흔한 비밀번호예요. 다른 비밀번호를 써 주세요.',
  UNIQUE: '이미 쓰고 있는 아이디예요. 다른 아이디를 써 주세요.',
}

async function handleSignup() {
  error.value = ''
  if (!passwordRules.value.every((rule) => rule.ok)) {
    error.value = '비밀번호 조건을 확인해 주세요.'
    return
  }
  if (form.password !== form.password_confirm) {
    error.value = '비밀번호가 서로 달라요.'
    return
  }
  loading.value = true
  try {
    const { data } = await api.post('accounts/signup/', {
      ...form,
      age_group: ageGroup.value || null,
    })
    // 60대 이상이면 서버가 큰 글씨 모드를 켜서 돌려줌
    if (data.easy_mode) auth.easyMode = true

    router.push({ name: 'login', query: { joined: '1' } })
  } catch (err) {
    const code = err.response?.data?.error?.code
    error.value = PASSWORD_ERRORS[code] ?? toKorean(getErrorMessage(err))
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthForm
    title="회원가입"
    submit-label="가입하기"
    :error="error"
    :loading="loading"
    @submit="handleSignup"
  >
    <label>
      아이디
      <input v-model="form.username" class="input" autocomplete="username" required />
    </label>
    <label>
      이메일
      <input v-model="form.email" class="input" type="email" autocomplete="email" required />
    </label>
    <div>
      <label>
        비밀번호
        <input
          v-model="form.password"
          class="input"
          type="password"
          autocomplete="new-password"
          required
        />
      </label>
      <ul class="rules">
        <li v-for="rule in passwordRules" :key="rule.label" :class="{ ok: rule.ok }">
          {{ rule.ok ? '✓' : '○' }} {{ rule.label }}
        </li>
      </ul>
    </div>
    <label>
      비밀번호 확인
      <input
        v-model="form.password_confirm"
        class="input"
        type="password"
        autocomplete="new-password"
        required
      />
    </label>
    <label>
      닉네임
      <input v-model="form.nickname" class="input" required />
    </label>

    <AgeGroupSelect v-model="ageGroup" />
  </AuthForm>
</template>

<style scoped>
.rules {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1rem;
  margin: 0.5rem 0 0;
  padding: 0;
  list-style: none;
  color: var(--color-muted);
  font-size: 0.875rem;
}
.rules .ok {
  color: var(--color-safe);
  font-weight: 700;
}
</style>
