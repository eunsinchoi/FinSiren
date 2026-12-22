<script setup>
defineProps({ analysis: { type: Object, required: true } })

const labels = { high: '위험', medium: '주의', low: '위험 미탐지', unknown: '판단 어려움' }
</script>

<template>
  <article class="analysis">
    <strong>문자 분석 · {{ labels[analysis.risk_level] ?? labels.unknown }}</strong>
    <span v-if="analysis.risk_score != null"> ({{ analysis.risk_score }}/100)</span>
    <p v-if="analysis.analysis_source === 'rules'">규칙과 유사 사례를 활용한 결과입니다.</p>
    <template v-if="analysis.summary?.length">
      <h4>세 줄 요약</h4>
      <ul>
        <li v-for="(line, index) in analysis.summary" :key="index">{{ line }}</li>
      </ul>
    </template>
    <p v-if="analysis.requested_action">
      <strong>문자가 요구한 행동</strong> {{ analysis.requested_action }}
    </p>
    <template v-if="analysis.glossary?.length">
      <h4>용어 풀이</h4>
      <dl v-for="(item, index) in analysis.glossary" :key="index">
        <dt>{{ item.term }}</dt>
        <dd>{{ item.meaning }}</dd>
      </dl>
    </template>
    <template v-if="analysis.risk_factors?.length">
      <h4>판단 근거</h4>
      <ul>
        <li v-for="(line, index) in analysis.risk_factors" :key="index">{{ line }}</li>
      </ul>
    </template>
    <template v-if="analysis.action_guide?.length">
      <h4>행동 가이드</h4>
      <ul>
        <li v-for="(line, index) in analysis.action_guide" :key="index">{{ line }}</li>
      </ul>
    </template>
    <small>이 판정은 참고용입니다. 공식 채널에서 직접 확인하세요.</small>
  </article>
</template>

<style scoped>
.analysis {
  padding: 1rem;
  border: 1px solid var(--color-soft);
  border-radius: var(--radius);
}
.analysis :is(p, ul, dl) {
  margin: 0.4rem 0;
}
.analysis ul {
  padding-inline-start: 1.25rem;
}
.analysis dt {
  font-weight: 700;
}
.analysis dd {
  margin-inline-start: 1rem;
}
</style>
