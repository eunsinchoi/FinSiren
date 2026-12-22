<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { fetchAllPages, getErrorMessage } from '@/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const postUrl = `community/posts/${route.params.id}/`

const post = ref(null)
const comments = ref([])
const newComment = ref('')
const editingId = ref(null) // 수정 중인 댓글
const editText = ref('')
const loading = ref(true)
const busy = ref(false) // 저장·삭제 요청이 겹치지 않게 막음
const error = ref('')

// 보던 탭·검색어·쪽 번호 그대로 목록으로 돌아감
const listRoute = computed(() => ({ name: 'post-list', query: route.query }))

const isMine = (item) => item.author.id === auth.user?.id
const formatDate = (value) =>
  new Date(value).toLocaleString('ko-KR', { dateStyle: 'medium', timeStyle: 'short' })

onMounted(async () => {
  try {
    const [{ data }, allComments] = await Promise.all([
      api.get(postUrl),
      fetchAllPages(`${postUrl}comments/`),
    ])
    post.value = data
    comments.value = allComments
  } catch (err) {
    error.value = err.response?.status === 404 ? '글을 찾을 수 없어요.' : getErrorMessage(err)
  } finally {
    loading.value = false
  }
})

async function run(action) {
  if (busy.value) return
  busy.value = true
  try {
    await action()
  } catch (err) {
    window.alert(getErrorMessage(err))
  } finally {
    busy.value = false
  }
}

const toggleLike = () =>
  run(async () => {
    const { data } = await (post.value.liked
      ? api.delete(`${postUrl}like/`)
      : api.put(`${postUrl}like/`))
    Object.assign(post.value, data) // { liked, like_count }
  })

const addComment = () =>
  run(async () => {
    if (!newComment.value.trim()) return
    const { data } = await api.post(`${postUrl}comments/`, { content: newComment.value })
    comments.value.push(data)
    newComment.value = ''
  })

function startEdit(comment) {
  editingId.value = comment.id
  editText.value = comment.content
}

const saveComment = (comment) =>
  run(async () => {
    if (!editText.value.trim()) return
    const { data } = await api.patch(`${postUrl}comments/${comment.id}/`, {
      content: editText.value,
    })
    Object.assign(comment, data) // 개인정보가 가려진 내용과 is_edited
    editingId.value = null
  })

function removeComment(id) {
  if (!window.confirm('댓글을 삭제할까요?')) return
  run(async () => {
    await api.delete(`${postUrl}comments/${id}/`)
    comments.value = comments.value.filter((comment) => comment.id !== id)
  })
}

function removePost() {
  if (!window.confirm('글을 삭제할까요? 삭제한 글은 되돌릴 수 없어요.')) return
  run(async () => {
    await api.delete(postUrl)
    router.replace(listRoute.value)
  })
}
</script>

<template>
  <RouterLink :to="listRoute" class="back">← 목록으로</RouterLink>

  <p v-if="loading">불러오는 중...</p>
  <p v-else-if="error" class="error-text">{{ error }}</p>

  <template v-else>
    <article class="card">
      <h1>{{ post.title }}</h1>
      <p class="meta">
        {{ post.author.nickname || '익명' }} · {{ formatDate(post.created_at) }}
        <template v-if="post.is_edited"> · 수정됨</template>
      </p>
      <p class="content">{{ post.content }}</p>
      <div class="actions">
        <button
          type="button"
          class="btn"
          :aria-label="`좋아요 ${post.like_count}개`"
          :aria-pressed="post.liked"
          :disabled="busy"
          @click="toggleLike"
        >
          <span class="heart">{{ post.liked ? '♥' : '♡' }}</span> {{ post.like_count }}
        </button>
        <div v-if="isMine(post)" class="owner">
          <RouterLink
            :to="{ name: 'post-edit', params: { id: post.id }, query: route.query }"
            class="btn"
            >수정</RouterLink
          >
          <button type="button" class="btn" :disabled="busy" @click="removePost">삭제</button>
        </div>
      </div>
    </article>

    <section class="card">
      <h2>댓글 {{ comments.length }}</h2>
      <ul>
        <li v-for="comment in comments" :key="comment.id">
          <p class="meta">
            {{ comment.author.nickname || '익명' }} · {{ formatDate(comment.created_at) }}
            <template v-if="comment.is_edited"> · 수정됨</template>
            <template v-if="isMine(comment) && editingId !== comment.id">
              <button
                type="button"
                class="text-button"
                :disabled="busy"
                @click="startEdit(comment)"
              >
                수정
              </button>
              <button
                type="button"
                class="text-button"
                :disabled="busy"
                @click="removeComment(comment.id)"
              >
                삭제
              </button>
            </template>
          </p>
          <form v-if="editingId === comment.id" @submit.prevent="saveComment(comment)">
            <textarea
              v-model="editText"
              class="input"
              rows="2"
              aria-label="댓글 수정"
              required
            ></textarea>
            <button type="button" class="btn" :disabled="busy" @click="editingId = null">
              취소
            </button>
            <button type="submit" class="btn btn-primary" :disabled="busy">저장</button>
          </form>
          <p v-else class="content">{{ comment.content }}</p>
        </li>
      </ul>
      <form @submit.prevent="addComment">
        <textarea
          v-model="newComment"
          class="input"
          rows="2"
          placeholder="댓글을 남겨보세요"
          aria-label="댓글 내용"
          required
        ></textarea>
        <button type="submit" class="btn btn-primary" :disabled="busy">등록</button>
      </form>
    </section>
  </template>
</template>

<style scoped>
.back {
  color: var(--color-muted);
}
.back:hover {
  color: var(--color-primary);
}
.card {
  margin-top: 1rem;
}
h1 {
  margin: 0 0 0.25rem;
  font-size: 1.5rem;
}
h2 {
  margin: 0 0 1rem;
  font-size: 1.125rem;
}
.meta {
  margin: 0;
  color: var(--color-muted);
  font-size: 0.875rem;
}
.content {
  margin: 0.25rem 0 0;
  white-space: pre-line;
}
article .content {
  margin: 1.5rem 0;
}
.heart {
  color: var(--color-danger);
}
.actions {
  display: flex;
  justify-content: space-between;
}
.owner {
  display: flex;
  gap: 0.5rem;
}
ul {
  margin: 0;
  padding: 0;
  list-style: none;
}
li {
  padding: 0.875rem 0;
  border-top: 1px solid var(--color-border);
}
.text-button {
  margin-left: 0.5rem;
  padding: 0;
  border: none;
  background: none;
  color: var(--color-muted);
  text-decoration: underline;
}
form {
  display: flex;
  align-items: flex-end;
  gap: 0.5rem;
  margin-top: 1rem;
}
textarea {
  flex: 1;
  min-width: 0;
  resize: vertical;
}
form .btn {
  flex-shrink: 0;
}
/* 좁은 화면에서는 댓글 수정 칸을 넓게 쓰고 버튼은 아랫줄로 */
@media (max-width: 600px) {
  li form {
    flex-wrap: wrap;
    justify-content: flex-end;
  }
  li textarea {
    flex-basis: 100%;
  }
}
</style>
