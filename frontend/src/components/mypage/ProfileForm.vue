<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import api, { getErrorMessage } from '@/api'
import AuthForm from '@/components/auth/AuthForm.vue'
import PasswordRules from '@/components/auth/PasswordRules.vue'
import { useAuthStore } from '@/stores/auth'
import { isValidPassword, PASSWORD_ERRORS } from '@/utils/password'

const props = defineProps({
  profile: { type: Object, required: true }, // GET accounts/me/ 응답
  verificationToken: { type: String, required: true },
})
const emit = defineEmits(['verification-failed'])

const auth = useAuthStore()
const router = useRouter()

const form = reactive({ nickname: '', password: '', passwordConfirm: '' })
const error = ref('')
const saved = ref(false)
const loading = ref(false)

const passwordEntered = computed(() => Boolean(form.password || form.passwordConfirm))

// 다시 고치기 시작하면 '저장했어요' 문구를 숨김
watch(form, () => (saved.value = false), { flush: 'sync' })

async function handleSave() {
  error.value = ''
  saved.value = false

  // 바뀐 항목만 전송. 비워 둔 칸은 기존 값을 유지
  const changes = {}
  const nickname = form.nickname.trim()
  if (nickname && nickname !== props.profile.nickname) changes.nickname = nickname
  if (passwordEntered.value) {
    if (!isValidPassword(form.password)) {
      error.value = '비밀번호 조건을 확인해 주세요.'
      return
    }
    if (form.password !== form.passwordConfirm) {
      error.value = '비밀번호가 서로 달라요.'
      return
    }
    changes.new_password = form.password
    changes.new_password_confirm = form.passwordConfirm
  }
  if (!Object.keys(changes).length) {
    // 지금과 같은 닉네임을 입력한 경우도 저장한 것으로 보고 홈으로 이동
    if (nickname) router.push({ name: 'home' })
    else saved.value = true
    return
  }

  loading.value = true
  try {
    const { data } = await api.patch('accounts/me/', changes, {
      headers: { 'X-Password-Verification': props.verificationToken },
    })
    const { reauthentication_required: needsLogin, ...user } = data
    // 비밀번호를 바꾸면 기존 토큰이 모두 무효가 되어 다시 로그인해야 함
    if (needsLogin) {
      auth.logout()
      router.push({ name: 'login', query: { passwordChanged: '1' } })
      return
    }
    auth.setUser(user)
    router.push({ name: 'home' })
  } catch (err) {
    const code = err.response?.data?.error?.code
    if (code?.startsWith('PASSWORD_VERIFICATION_')) {
      emit('verification-failed')
      return
    }
    error.value =
      PASSWORD_ERRORS[code] ??
      getErrorMessage(err)
        .replace(/^nickname /, '닉네임: ')
        .replace(/^new_password(_confirm)? /, '새 비밀번호: ')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthForm
    title="마이페이지"
    submit-label="저장"
    :error="error"
    :loading="loading"
    @submit="handleSave"
  >
    <p>
      현재 닉네임: <strong>{{ profile.nickname }}</strong>
    </p>
    <p>바꾸고 싶은 항목만 입력해 주세요. 비워 둔 칸은 그대로 유지돼요.</p>
    <label>
      닉네임
      <input
        v-model="form.nickname"
        class="input"
        maxlength="30"
        autocomplete="off"
        placeholder="바꿀 때만 입력해 주세요"
      />
    </label>
    <div>
      <label>
        새 비밀번호
        <input
          v-model="form.password"
          class="input"
          type="password"
          autocomplete="new-password"
          placeholder="바꿀 때만 입력해 주세요"
        />
      </label>
      <PasswordRules v-if="passwordEntered" :password="form.password" />
    </div>
    <label>
      새 비밀번호 확인
      <input
        v-model="form.passwordConfirm"
        class="input"
        type="password"
        autocomplete="new-password"
        placeholder="바꿀 때만 입력해 주세요"
      />
    </label>
    <p class="hint">※ 비밀번호를 바꾸면 모든 기기에서 로그아웃되어 다시 로그인해야 해요</p>
    <p v-if="saved" class="saved" role="status">저장했어요.</p>
  </AuthForm>
</template>

<style scoped>
p {
  margin: 0;
}
.hint {
  color: var(--color-muted);
  font-size: 0.875rem;
}
.saved {
  color: var(--color-safe);
  font-weight: 700;
}
</style>
