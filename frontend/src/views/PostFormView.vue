<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import api, { getErrorMessage } from '@/api'

// 서버의 글 종류(Post.Category)
const CATEGORIES = [
  { value: 'HELP', label: '도움 요청' },
  { value: 'ALERT', label: '사기 주의 알림' },
]

const router = useRouter()
const category = ref('HELP')
const title = ref('')
const content = ref('')
const saving = ref(false)
const error = ref('')

async function handleSubmit() {
  if (saving.value) return
  if (!title.value.trim() || !content.value.trim()) {
    error.value = '제목과 내용을 모두 입력해 주세요.'
    return
  }
  saving.value = true
  error.value = ''
  try {
    const { data } = await api.post('community/posts/', {
      category: category.value,
      title: title.value,
      content: content.value,
    })
    // 뒤로 가기를 눌렀을 때 빈 글쓰기 화면이 나오지 않도록 replace 사용
    router.replace({ name: 'post-detail', params: { id: data.id } })
  } catch (err) {
    error.value = getErrorMessage(err)
    saving.value = false
  }
}
</script>

<template>
  <h1>글쓰기</h1>

  <form class="card" @submit.prevent="handleSubmit">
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
      <RouterLink :to="{ name: 'post-list' }" class="btn">취소</RouterLink>
      <button type="submit" class="btn btn-primary" :disabled="saving">
        {{ saving ? '등록 중...' : '등록' }}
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
