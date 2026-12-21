<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import api, { getErrorMessage } from '@/api'

// 모든 사기 유형에 공통으로 보여주는 공식 기관
const HELP_SITES = [
  {
    name: '피싱안심SOS',
    phone: '1394',
    text: '보이스피싱·문자 사기 상담과 신고',
    url: 'https://www.counterscam112.go.kr',
  },
  {
    name: '금융감독원 보이스피싱지킴이',
    phone: '1332',
    text: '돈을 보냈을 때 지급정지와 피해구제 안내',
    url: 'https://www.fss.or.kr/fss/main/sub1voice.do?menuNo=200012',
  },
  {
    name: 'KISA 보호나라',
    phone: '118',
    text: '의심 문자와 악성 앱 상담',
    url: 'https://www.boho.or.kr',
  },
  {
    name: '어카운트인포',
    text: '내 명의 계좌 확인과 한꺼번에 지급정지',
    url: 'https://www.payinfo.or.kr',
  },
]

// DB에는 출처 주소가 하나뿐이라, 나머지 기관의 주소는 여기서 연결
const SOURCE_URLS = {
  금융감독원: 'https://www.fss.or.kr/fss/main/sub1voice.do?menuNo=200012',
  금융위원회: 'https://www.fsc.go.kr/no010101/86250',
  한국인터넷진흥원: 'https://www.kisa.or.kr/1020601',
}

const route = useRoute()
const scam = ref(null)
const error = ref('')

onMounted(async () => {
  try {
    const { data } = await api.get(`fraud/${route.params.id}/`)
    scam.value = data
  } catch (err) {
    error.value =
      err.response?.status === 404 ? '사기 유형을 찾을 수 없어요.' : getErrorMessage(err)
  }
})

// 줄바꿈으로 구분된 글을 항목별로 나눔
function toLines(text) {
  return text.split('\n').filter((line) => line.trim())
}

// description은 '설명 [예시 문자] 예시' 형식 (예시는 없어도 됨)
const descriptionParts = computed(() => scam.value?.description.split('[예시 문자]') ?? [])
const description = computed(() => descriptionParts.value[0]?.trim())
// 링크만 파란색으로 보이도록 글과 링크를 나눔
const example = computed(() => descriptionParts.value[1]?.trim().split(/(https?:\/\/\S+)/))

// response_guide는 한 줄에 '상황: 해결 방법' 하나씩
const guides = computed(() =>
  toLines(scam.value?.response_guide ?? '').map((line) => {
    const [title, ...rest] = line.split(': ')
    return rest.length ? { title, text: rest.join(': ') } : { title: '', text: line }
  }),
)

// '안랩, 금융감독원' → 기관마다 링크 하나씩
const sources = computed(() =>
  (scam.value?.source ?? '').split(', ').map((name) => ({
    name,
    url: SOURCE_URLS[name] ?? scam.value.source_url,
  })),
)
</script>

<template>
  <RouterLink :to="{ name: 'scam-list', query: route.query }" class="back"
    >← 사기 유형 목록</RouterLink
  >

  <p v-if="error" class="error-text">{{ error }}</p>
  <p v-else-if="!scam">불러오는 중...</p>

  <article v-else class="card">
    <h1>{{ scam.title }}</h1>
    <h2>어떤 사기인가요?</h2>
    <p>{{ description }}</p>
    <figure v-if="example" class="example">
      <figcaption>이런 문자가 와요 (예시)</figcaption>
      <p>
        <span
          v-for="(part, index) in example"
          :key="index"
          :class="{ url: part.startsWith('http') }"
          >{{ part }}</span
        >
      </p>
    </figure>
    <h2>이렇게 예방하세요</h2>
    <ul class="tips">
      <li v-for="line in toLines(scam.prevention)" :key="line">{{ line }}</li>
    </ul>
    <h2>이럴 땐 이렇게 하세요</h2>
    <ul class="guides">
      <li v-for="guide in guides" :key="guide.text">
        <strong v-if="guide.title">{{ guide.title }}</strong>
        <span>{{ guide.text }}</span>
      </li>
    </ul>
    <h2>도움받을 수 있는 곳</h2>
    <ul class="sites">
      <li v-for="site in HELP_SITES" :key="site.name">
        <div>
          <a :href="site.url" target="_blank" rel="noopener">{{ site.name }} ↗</a>
          <span>{{ site.text }}</span>
        </div>
        <a v-if="site.phone" :href="`tel:${site.phone}`" class="phone">☎ {{ site.phone }}</a>
      </li>
    </ul>
    <small>
      출처:
      <a
        v-for="source in sources"
        :key="source.name"
        :href="source.url"
        target="_blank"
        rel="noopener"
        >{{ source.name }}</a
      >
    </small>
  </article>
</template>

<style scoped>
.back {
  display: inline-block;
  margin-bottom: 1rem;
  color: var(--color-primary);
}
h1 {
  margin-top: 0;
}
h2 {
  margin: 3.5rem 0 0.75rem;
  color: var(--color-primary);
  font-size: 1.125rem;
}
h1 + h2 {
  margin-top: 1.5rem;
}
/* 관리자가 입력한 줄바꿈을 그대로 표시 */
article p {
  margin: 0;
  white-space: pre-line;
}
.example {
  --bubble: #e5e5e5;
  max-width: 28rem;
  margin: 1rem 0 0;
}
.example figcaption {
  margin-bottom: 0.4rem;
  color: var(--color-muted);
  font-size: 0.875rem;
  font-weight: 700;
}
.example p {
  position: relative;
  isolation: isolate;
  width: fit-content;
  margin-left: 0.6rem;
  padding: 1rem 1.25rem;
  border-radius: 18px;
  background: var(--bubble);
  color: #1f2937;
}
/* 말풍선 꼬리: 회색 조각을 붙이고 바깥쪽을 카드 배경색으로 깎아냄 */
.example p::before,
.example p::after {
  content: '';
  position: absolute;
  bottom: 0;
  z-index: -1;
  height: 18px;
}
.example p::before {
  left: -8px;
  width: 20px;
  border-bottom-right-radius: 16px;
  background: var(--bubble);
}
.example p::after {
  left: -10px;
  width: 10px;
  border-bottom-right-radius: 10px;
  background: var(--color-surface);
}
/* 링크처럼 보이기만 하고 눌리지 않음 */
.example .url {
  color: #1a73d9;
  text-decoration: underline;
}
.tips {
  margin: 0;
  padding-left: 1.25rem;
  list-style: disc;
}
.tips li + li {
  margin-top: 0.4rem;
}
.guides {
  display: grid;
  gap: 0.75rem;
  margin: 0;
  padding: 0;
  list-style: none;
}
.guides li {
  padding: 1rem 1.25rem;
  border-radius: var(--radius);
  background: var(--color-soft);
}
.guides strong {
  display: block;
  margin-bottom: 0.25rem;
  color: var(--color-primary);
}
.sites {
  margin: 0;
  padding: 0;
  list-style: none;
}
.sites li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.875rem 0;
  border-bottom: 1px solid var(--color-border);
}
.sites div a {
  font-weight: 700;
  text-decoration: underline;
}
.sites span {
  display: block;
  color: var(--color-muted);
}
.phone {
  flex-shrink: 0;
  color: var(--color-primary);
  font-weight: 700;
}
small {
  display: block;
  margin-top: 2rem;
  color: var(--color-muted);
}
small a {
  margin-right: 0.75rem;
  text-decoration: underline;
}
</style>
