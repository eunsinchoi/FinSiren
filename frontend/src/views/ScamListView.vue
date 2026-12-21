<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import api, { getErrorMessage } from '@/api'

// 보낸 사람별 탭. key는 사기 유형 데이터의 category 값
const TABS = [
  { key: undefined, label: '전체' },
  { key: 'agency', label: '금융·정부기관' },
  { key: 'family', label: '가족·지인' },
  { key: 'money', label: '일자리·돈' },
  { key: 'etc', label: '기타' },
]

// 제목별 아이콘 (public/scam-icons, Lucide). 제목을 바꾸면 여기도 함께 수정
const ICONS = {
  '금융기관 사칭': 'credit-card',
  '정부기관 사칭': 'landmark',
  '구인 사기': 'briefcase-business',
  '텔레그램 사칭': 'send',
  '대출 사기': 'hand-coins',
  '택배 사칭': 'package',
  '부고 위장': 'flower-2',
  '공모주 사칭': 'chart-line',
  '청첩장 위장': 'heart',
  '가족 사칭': 'users',
}

const route = useRoute()
const scams = ref([])
const loading = ref(true)
const error = ref('')

// 고른 탭은 주소(?from=family)에 두어 상세를 보고 돌아와도 유지
const visibleScams = computed(() =>
  route.query.from ? scams.value.filter((scam) => scam.category === route.query.from) : scams.value,
)

// 서버가 10개씩 나눠 보내므로 다음 페이지가 없을 때까지 받아옴
async function fetchAllScams() {
  const all = []
  let hasNext = true
  for (let page = 1; hasNext; page++) {
    const { data } = await api.get('fraud/', { params: { page } })
    all.push(...data.results)
    hasNext = Boolean(data.next)
  }
  return all
}

onMounted(async () => {
  try {
    scams.value = await fetchAllScams()
  } catch (err) {
    error.value = getErrorMessage(err)
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <h1>사기 유형</h1>
  <p>자주 쓰이는 수법을 미리 알아두면 피해를 막을 수 있어요.</p>

  <p v-if="loading">불러오는 중...</p>
  <p v-else-if="error" class="error-text">{{ error }}</p>
  <p v-else-if="scams.length === 0">아직 등록된 사기 유형이 없어요.</p>

  <template v-else>
    <h2 id="sender">누가 보냈나요?</h2>
    <nav class="tabs" aria-labelledby="sender">
      <RouterLink
        v-for="tab in TABS"
        :key="tab.label"
        :to="{ query: { from: tab.key } }"
        replace
        class="tab"
        :class="{ selected: route.query.from === tab.key }"
        :aria-current="route.query.from === tab.key ? 'true' : undefined"
      >
        {{ tab.label }}
      </RouterLink>
    </nav>

    <p v-if="visibleScams.length === 0">여기에 해당하는 사기 유형이 없어요.</p>
    <div class="list">
      <RouterLink
        v-for="scam in visibleScams"
        :key="scam.id"
        :to="{ name: 'scam-detail', params: { id: scam.id }, query: route.query }"
        class="card"
      >
        <img
          :src="`/scam-icons/${ICONS[scam.title] ?? 'triangle-alert'}.svg`"
          alt=""
          class="icon"
        />
        <h3>{{ scam.title }}</h3>
        <p>{{ scam.summary }}</p>
      </RouterLink>
    </div>
  </template>
</template>

<style scoped>
h2 {
  margin: 2rem 0 0.75rem;
  font-size: 1.125rem;
}
.tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.tab {
  padding: 0.5rem 1.125rem;
  border: 1px solid var(--color-muted);
  border-radius: 999px;
  background: var(--color-surface);
}
.tab:hover {
  border-color: var(--color-primary);
  background: var(--color-soft);
}
.tab.selected {
  border-color: var(--color-primary);
  background: var(--color-primary);
  color: white;
  font-weight: 700;
}
.list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(18rem, 100%), 1fr));
  gap: 1rem;
  margin-top: 1.5rem;
}
.card {
  padding: 1.5rem;
}
.card:hover {
  border-color: var(--color-primary);
}
.icon {
  display: block;
  width: 2rem;
  height: 2rem;
  margin-bottom: 0.875rem;
}
h3 {
  margin: 0 0 0.5rem;
  font-size: 1.125rem;
}
.card p {
  margin: 0;
  color: var(--color-muted);
}
</style>
