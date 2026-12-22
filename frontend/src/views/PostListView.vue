<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { fetchAllPages, getErrorMessage } from '@/api'
import { useAuthStore } from '@/stores/auth'

const TABS = [
  { key: undefined, label: '최신순' },
  { key: 'popular', label: '인기순' },
  { key: 'mine', label: '내가 쓴 글' },
]
const PAGE_SIZE = 10

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const posts = ref([])
const loading = ref(true)
const error = ref('')
const keyword = ref('')

// 탭·검색어·쪽 번호는 주소(?tab=popular&q=택배&page=2)에 두어 상세를 보고 돌아와도 유지
const search = computed(() => String(route.query.q ?? '').trim())

// 검색 후 뒤로 가기를 해도 입력창과 결과가 일치하도록 맞춤
watch(search, (value) => (keyword.value = value), { immediate: true })

// 서버에 정렬·검색 기능이 없어서 전체 글을 받아 화면에서 처리 (서버는 최신순으로 보내줌)
const visiblePosts = computed(() => {
  const word = search.value.toLowerCase()
  const found = posts.value.filter(
    (post) =>
      (route.query.tab !== 'mine' || post.author.id === auth.user?.id) &&
      `${post.title}\n${post.content}`.toLowerCase().includes(word),
  )
  if (route.query.tab !== 'popular') return found
  // 좋아요가 같으면 댓글이 많은 글이 먼저
  return found.sort((a, b) => b.like_count - a.like_count || b.comment_count - a.comment_count)
})

const pageCount = computed(() => Math.max(1, Math.ceil(visiblePosts.value.length / PAGE_SIZE)))
const page = computed(() =>
  Math.min(Math.max(1, Math.trunc(Number(route.query.page)) || 1), pageCount.value),
)
const pagePosts = computed(() =>
  visiblePosts.value.slice((page.value - 1) * PAGE_SIZE, page.value * PAGE_SIZE),
)

const emptyMessage = computed(() => {
  if (search.value) return `'${search.value}'에 대한 글을 찾지 못했어요.`
  if (route.query.tab === 'mine') return '아직 작성한 글이 없어요.'
  return '아직 등록된 글이 없어요. 첫 글을 남겨보세요.'
})

function handleSearch() {
  router.push({ query: { tab: route.query.tab, q: keyword.value.trim() || undefined } })
}

onMounted(async () => {
  try {
    posts.value = await fetchAllPages('community/posts/')
  } catch (err) {
    error.value = getErrorMessage(err)
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <h1>커뮤니티</h1>

  <nav class="tabs" aria-label="글 목록 종류">
    <RouterLink
      v-for="tab in TABS"
      :key="tab.label"
      :to="{ query: { tab: tab.key, q: route.query.q } }"
      replace
      class="tab"
      :class="{ selected: route.query.tab === tab.key }"
      :aria-current="route.query.tab === tab.key ? 'true' : undefined"
    >
      {{ tab.label }}
    </RouterLink>
  </nav>

  <p v-if="loading">불러오는 중...</p>
  <p v-else-if="error" class="error-text">{{ error }}</p>

  <template v-else>
    <table>
      <thead>
        <tr>
          <th scope="col">제목</th>
          <th scope="col" class="author">글쓴이</th>
          <th scope="col" class="count">조회</th>
          <th scope="col" class="count">댓글</th>
          <th scope="col" class="count">좋아요</th>
        </tr>
      </thead>
      <tbody>
        <tr v-if="pagePosts.length === 0">
          <td colspan="5" class="empty">{{ emptyMessage }}</td>
        </tr>
        <tr v-for="post in pagePosts" :key="post.id">
          <td class="title">
            <RouterLink :to="{ name: 'post-detail', params: { id: post.id }, query: route.query }">
              {{ post.title }}
            </RouterLink>
          </td>
          <td class="author">{{ post.author.nickname || '익명' }}</td>
          <!-- 서버가 아직 조회수(view_count)를 보내지 않아 그동안은 '-'로 표시 -->
          <td class="count" data-label="조회">{{ post.view_count ?? '-' }}</td>
          <td class="count" data-label="댓글">{{ post.comment_count }}</td>
          <td class="count" data-label="좋아요">{{ post.like_count }}</td>
        </tr>
      </tbody>
    </table>

    <nav v-if="pageCount > 1" class="pages" aria-label="쪽 이동">
      <RouterLink
        v-for="number in pageCount"
        :key="number"
        :to="{ query: { ...route.query, page: number } }"
        class="page"
        :class="{ selected: number === page }"
        :aria-current="number === page ? 'page' : undefined"
      >
        {{ number }}
      </RouterLink>
    </nav>
  </template>

  <div class="bottom">
    <form role="search" @submit.prevent="handleSearch">
      <input
        v-model="keyword"
        type="search"
        class="input"
        placeholder="원하는 글을 찾아보세요"
        aria-label="글 검색"
      />
      <button type="submit" class="btn">검색</button>
    </form>
    <RouterLink :to="{ name: 'post-form' }" class="btn btn-primary">글쓰기</RouterLink>
  </div>
</template>

<style scoped>
.tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.tab {
  padding: 0.5rem 1.125rem;
  border: 1px solid var(--color-border);
  border-radius: 999px;
  background: var(--color-surface);
}
.tab:hover {
  border-color: var(--color-primary);
}
.tab.selected {
  border-color: var(--color-soft);
  background: var(--color-soft);
  color: var(--color-primary);
  font-weight: 700;
}

table {
  width: 100%;
  margin-top: 1.25rem;
  border-top: 1px solid var(--color-text);
  border-collapse: collapse;
  background: var(--color-surface);
}
tr {
  border-bottom: 1px solid var(--color-border);
}
tbody tr:hover {
  background: var(--color-soft);
}
th,
td {
  padding: 0.75rem 0.5rem;
}
.title a {
  display: block;
}
.title a:hover {
  text-decoration: underline;
}
.author {
  width: 9rem;
  text-align: center;
}
.count {
  width: 4.5rem;
  text-align: center;
}
td.author,
td.count {
  color: var(--color-muted);
}
.empty {
  padding: 3rem 1rem;
  text-align: center;
}

.pages {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.25rem;
  margin-top: 1.25rem;
}
.page {
  min-width: 2.25rem;
  padding: 0.25rem 0.5rem;
  border-radius: 8px;
  text-align: center;
}
.page:hover {
  background: var(--color-soft);
}
.page.selected {
  background: var(--color-primary);
  color: white;
  font-weight: 700;
}

.bottom {
  display: flex;
  justify-content: center;
  gap: 0.5rem;
  margin-top: 1.5rem;
}
form {
  display: flex;
  flex: 1;
  gap: 0.5rem;
  max-width: 32rem;
}
.input {
  flex: 1;
  min-width: 0;
}
.btn {
  flex-shrink: 0;
}

/* 좁은 화면: 제목 아래에 나머지 정보를 한 줄로 표시 */
@media (max-width: 640px) {
  thead {
    display: none;
  }
  tbody tr {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem 0.75rem;
    padding: 0.75rem 0.5rem;
  }
  td {
    padding: 0;
  }
  .title,
  .empty {
    width: 100%;
  }
  td.author,
  td.count {
    width: auto;
    font-size: 0.875rem;
  }
  td.count::before {
    content: attr(data-label) ' ';
  }
  .bottom {
    flex-wrap: wrap;
  }
  form {
    flex-basis: 100%;
    max-width: none;
  }
  .bottom > .btn {
    flex: 1;
  }
  .btn {
    padding-inline: 1rem;
  }
}
</style>
