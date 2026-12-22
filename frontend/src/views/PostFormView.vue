<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { getErrorMessage } from '@/api'
import { useAuthStore } from '@/stores/auth'

// 서버의 글 종류(Post.Category)
const CATEGORIES = [
  { value: 'HELP', label: '도움 요청' },
  { value: 'ALERT', label: '사기 주의 알림' },
]

// 주소에 글 번호가 있으면(/community/:id/edit) 글쓰기 대신 글 수정
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const postId = route.params.id
const loading = ref(Boolean(postId))
const loadError = ref('')
const category = ref('HELP')
const title = ref('')
const content = ref('')
const saving = ref(false)
const error = ref('')

onMounted(async () => {
  if (!postId) return
  try {
    const { data } = await api.get(`community/posts/${postId}/`)
    if (data.author.id !== auth.user?.id) {
      loadError.value = '내가 쓴 글만 수정할 수 있어요.'
      return
    }
    category.value = data.category
    title.value = data.title
    content.value = data.content
  } catch (err) {
    loadError.value = err.response?.status === 404 ? '글을 찾을 수 없어요.' : getErrorMessage(err)
  } finally {
    loading.value = false
  }
})

// 수정을 마치거나 취소하면 보던 글로 돌아감
function backToPost() {
  const detail = router.resolve({ name: 'post-detail', params: { id: postId }, query: route.query })
  // 글에서 넘어왔으면 뒤로 가기를 써서 방문 기록에 같은 글이 두 번 남지 않게 함
  if (window.history.state?.back === detail.fullPath) router.back()
  else router.replace(detail)
}

async function handleSubmit() {
  if (saving.value) return
  if (!title.value.trim() || !content.value.trim()) {
    error.value = '제목과 내용을 모두 입력해 주세요.'
    return
  }
  saving.value = true
  error.value = ''
  try {
    const body = { category: category.value, title: title.value, content: content.value }
    if (postId) {
      await api.patch(`community/posts/${postId}/`, body)
      backToPost()
      return
    }
    const { data } = await api.post('community/posts/', body)
    // 뒤로 가기를 눌렀을 때 빈 글쓰기 화면이 나오지 않도록 replace 사용
    router.replace({ name: 'post-detail', params: { id: data.id } })
  } catch (err) {
    error.value = getErrorMessage(err)
    saving.value = false
  }
}
</script>

<template>
  <h1>{{ postId ? '글 수정' : '글쓰기' }}</h1>

  <p v-if="loading">불러오는 중...</p>
  <p v-else-if="loadError" class="error-text">{{ loadError }}</p>

  <form v-else class="card" @submit.prevent="handleSubmit">
    <fieldset>
      <legend>글 종류</legend>
      <label v-for="item in CATEGORIES" :key="item.value" class="option">
        <input v-model="category" type="radio" name="category" :value="item.value" />
        {{ item.label }}
      </label>
    </fieldset>

    <label for="title">제목</label>
    <input id="title" v-model="title" class="input" maxlength="100" required />

    <label for="content">내용</label>
    <textarea id="content" v-model="content" class="input" rows="12" required></textarea>
    <p class="hint">전화번호, 카드번호 같은 개인정보는 되도록 적지 마세요.</p>

    <p v-if="error" class="error-text" role="alert">{{ error }}</p>

    <div class="actions">
      <button v-if="postId" type="button" class="btn" @click="backToPost">취소</button>
      <RouterLink v-else :to="{ name: 'post-list' }" class="btn">취소</RouterLink>
      <button type="submit" class="btn btn-primary" :disabled="saving">
        {{ postId ? (saving ? '저장 중...' : '저장') : saving ? '등록 중...' : '등록' }}
      </button>
    </div>
  </form>
</template>

<style scoped>
fieldset {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1.5rem;
  margin: 0;
  padding: 0;
  border: none;
}
legend,
form > label {
  display: block;
  margin-bottom: 0.5rem;
  font-weight: 700;
}
form > label {
  margin-top: 1.5rem;
}
textarea {
  display: block;
  resize: vertical;
}
.hint {
  margin: 0.5rem 0 0;
  color: var(--color-muted);
}
.actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.5rem;
  margin-top: 1.5rem;
}
</style>
