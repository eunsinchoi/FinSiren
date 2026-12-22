import axios from 'axios'
import router from '@/router'
import { useAuthStore } from '@/stores/auth'

const BASE_URL =
  import.meta.env.VITE_API_BASE_URL || '/api/v1/finsiren/'

const api = axios.create({ baseURL: BASE_URL, timeout: 10000 })

// 요청 전: 토큰 첨부
api.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.accessToken) {
    config.headers.Authorization = `Bearer ${auth.accessToken}`
  }
  return config
})

// 여러 요청이 동시에 401이 나도 재발급은 한 번만 하기 위한 변수
let refreshing = null

function refreshAccessToken() {
  const auth = useAuthStore()
  refreshing ??= axios
    .post(`${BASE_URL}accounts/token/refresh/`, { refresh: auth.refreshToken })
    .then(({ data }) => auth.setTokens(data.access, data.refresh ?? auth.refreshToken))
    .finally(() => {
      refreshing = null
    })
  return refreshing
}

// 응답 후: 401이면 토큰을 재발급하고 한 번만 재시도
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const auth = useAuthStore()
    const original = error.config
    const canRetry =
      error.response?.status === 401 &&
      auth.refreshToken &&
      !original._retry &&
      original.url !== 'accounts/login/'

    if (!canRetry) return Promise.reject(error)

    original._retry = true
    try {
      await refreshAccessToken()
    } catch (refreshError) {
      if (refreshError.response?.status === 401) {
        auth.logout()
        // 다시 로그인하면 보던 화면으로 돌아오도록 주소를 함께 넘김
        const route = router.currentRoute.value
        if (route.name !== 'login') {
          router.push({ name: 'login', query: { redirect: route.fullPath } })
        }
      }
      return Promise.reject(refreshError)
    }
    return api(original)
  },
)

// 서버가 10개씩 나눠 보내는 목록을 끝까지 받아옴
export async function fetchAllPages(url) {
  const all = []
  let hasNext = true
  for (let page = 1; hasNext; page++) {
    const { data } = await api.get(url, { params: { page } })
    all.push(...data.results)
    hasNext = Boolean(data.next)
  }
  return all
}

// 화면에 보여줄 에러 문구
export function getErrorMessage(error) {
  return (
    error.response?.data?.error?.message ?? '서버에 연결할 수 없어요. 잠시 후 다시 시도해 주세요.'
  )
}

export default api
