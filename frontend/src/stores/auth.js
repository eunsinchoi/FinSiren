import { defineStore } from 'pinia'
import { ref, computed, watch } from 'vue'

export const useAuthStore = defineStore('auth', () => {
  const accessToken = ref(localStorage.getItem('access') || '')
  const refreshToken = ref(localStorage.getItem('refresh') || '')
  const user = ref(null) // { nickname, age_group, easy_mode }
  const easyMode = ref(localStorage.getItem('easyMode') === 'true')

  const isLoggedIn = computed(() => !!accessToken.value)

  watch(
    easyMode,
    (on) => {
      localStorage.setItem('easyMode', String(on))
      document.documentElement.classList.toggle('easy-mode', on)
    },
    { immediate: true },
  )

  function setTokens(access, refresh) {
    accessToken.value = access
    refreshToken.value = refresh
    localStorage.setItem('access', access)
    localStorage.setItem('refresh', refresh)
  }

  function logout() {
    accessToken.value = ''
    refreshToken.value = ''
    user.value = null
    localStorage.removeItem('access')
    localStorage.removeItem('refresh')
  }

  return { accessToken, refreshToken, user, easyMode, isLoggedIn, setTokens, logout }
})
