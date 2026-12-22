<script setup>
import { computed } from 'vue'

// 서버의 문자 분석 결과 (risk_level이 unknown이면 이 카드를 쓰지 않음)
const props = defineProps({ analysis: { type: Object, required: true } })

const MAX_LINES = 4 // 한눈에 읽히도록 항목 수를 제한
const LEVELS = {
  high: { label: '위험', title: '사기가 의심되는 문자예요' },
  medium: { label: '주의', title: '조심해야 할 문자예요' },
  low: { label: '위험 낮음', title: '뚜렷한 위험은 찾지 못했어요' },
}

const level = computed(() => LEVELS[props.analysis.risk_level])
const reasons = computed(() => (props.analysis.risk_factors ?? []).slice(0, MAX_LINES))
const guides = computed(() => (props.analysis.action_guide ?? []).slice(0, MAX_LINES))

// 추천할 사기 유형 게시글 하나. AI가 고른 유형이 먼저이고, 없으면 가장 비슷한 유형 (서버가 비슷한 순으로 보냄)
const scam = computed(() => {
  const { scam_type_id: pickedId, recommendations = [] } = props.analysis
  const item = pickedId
    ? recommendations.find((row) => row.scam_type_id === pickedId)
    : recommendations[0]
  const id = pickedId ?? item?.scam_type_id
  return id ? { id, title: item?.title } : null
})

// 글자만 비슷한 추천으로는 단정하지 않고, AI가 유형을 골랐을 때만 제목에 이름을 씀
const title = computed(() => {
  const name = props.analysis.scam_type_id && scam.value?.title
  if (!name) return level.value.title
  return props.analysis.risk_level === 'high' ? `${name} 문자예요` : `${name} 문자일 수 있어요`
})
</script>

<template>
  <div class="analysis">
    <header>
      <span class="badge" :class="analysis.risk_level">
        {{ level.label }}
        <template v-if="analysis.risk_score != null">{{ analysis.risk_score }}점</template>
      </span>
      <strong class="title">{{ title }}</strong>
    </header>

    <template v-if="reasons.length">
      <h3>이렇게 판단했어요</h3>
      <ul>
        <li v-for="line in reasons" :key="line">{{ line }}</li>
      </ul>
    </template>

    <template v-if="guides.length">
      <h3>이렇게 하세요</h3>
      <ul>
        <li v-for="line in guides" :key="line">{{ line }}</li>
      </ul>
    </template>

    <RouterLink v-if="scam" :to="{ name: 'scam-detail', params: { id: scam.id } }" class="scam-link"
      >{{ scam.title || '비슷한 사기' }} 수법 알아보기 →</RouterLink
    >
  </div>
</template>

<style scoped>
header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 0.75rem;
}
.badge {
  padding: 0.3rem 0.9rem;
  border-radius: 999px;
  color: white;
  font-weight: 700;
  white-space: nowrap;
}
.badge.high {
  background: var(--color-danger);
}
.badge.medium {
  background: var(--color-warning);
}
.badge.low {
  background: var(--color-safe);
}
.title {
  font-size: 1.125rem;
}
h3 {
  margin: 1rem 0 0.5rem;
  font-size: 1rem;
}
ul {
  display: grid;
  gap: 0.5rem;
  margin: 0;
  padding: 0;
  list-style: none;
}
li {
  position: relative;
  padding-left: 0.75rem;
}
li::before {
  content: '·';
  position: absolute;
  left: 0;
}
.scam-link {
  display: block;
  margin-top: 1rem;
  padding: 0.75rem 1rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  background: var(--color-soft);
  font-weight: 700;
  text-align: center;
}
.scam-link:hover {
  border-color: var(--color-primary);
}
</style>
