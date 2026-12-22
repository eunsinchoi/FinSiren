<script setup>
import FinMascot from '@/components/common/FinMascot.vue'

// 대화 모드는 답변을 소리로 읽어주고, 채팅 모드는 글자로만 보여줌
const modes = [
  {
    value: 'voice',
    icon: 'MIC',
    title: '대화 모드',
    desc: ['AI가 소리 내어 답해요.', '말하기 버튼을 누르고 말로 물어보세요.'],
  },
  {
    value: 'text',
    icon: 'CHAT',
    title: '채팅 모드',
    desc: ['AI가 글자로만 답해요.', '시끄러운 곳에서 편해요.'],
  },
]
</script>

<template>
  <section class="select">
    <div class="greeting">
      <FinMascot size="5rem" />
      <p class="bubble">안녕하세요! 금융 문자 지킴이 핀이예요.</p>
    </div>

    <h1>어떤 방식으로 도와드릴까요?</h1>
    <p class="desc">받은 금융 문자가 의심되면 FinSiren에게 보여주세요</p>

    <div class="cards">
      <RouterLink
        v-for="mode in modes"
        :key="mode.value"
        :to="{ name: 'home', query: { mode: mode.value } }"
        class="card"
      >
        <span class="icon">{{ mode.icon }}</span>
        <strong>{{ mode.title }}</strong>
        <span class="card-desc">
          <template v-for="line in mode.desc" :key="line">{{ line }}<br /></template>
        </span>
      </RouterLink>
    </div>

    <p class="more">
      사기 수법이 궁금하다면?
      <RouterLink :to="{ name: 'scam-list' }">사기 유형 알아보기 →</RouterLink>
    </p>
  </section>
</template>

<style scoped>
.select {
  --mint: #e3f6ef;
  --mint-text: #13a37c;

  max-width: 640px;
  margin: 0 auto;
  padding: 1.5rem 0 2rem;
  text-align: center;
}
.greeting {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1.5rem;
  margin-left: -6rem;
}
.bubble {
  margin: 0;
  padding: 0.5rem 1rem;
  border: 1px solid var(--color-border);
  border-radius: 999px;
  background: var(--color-surface);
  font-size: 0.875rem;
  font-weight: 600;
}
h1 {
  margin: 1.25rem 0 0.5rem;
  font-size: clamp(1.5rem, 4vw, 2rem);
}
.desc {
  margin: 0 0 2.5rem;
  color: var(--color-muted);
}
.cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
  gap: 1.5rem;
}
.card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
  padding: 2rem 1rem;
  border: 1px solid var(--color-border);
  border-radius: 16px;
  background: var(--color-surface);
  color: var(--color-text);
  transition:
    border-color 0.15s,
    box-shadow 0.15s,
    transform 0.15s;
}
.card:hover,
.card:focus-visible {
  border-color: var(--mint-text);
  box-shadow: 0 12px 28px rgb(19 163 124 / 15%);
  transform: translateY(-2px);
}
.icon {
  display: grid;
  place-items: center;
  width: 4.75rem;
  height: 4.75rem;
  border-radius: 50%;
  background: var(--mint);
  color: var(--mint-text);
  font-size: 0.8rem;
  font-weight: 700;
}
.card strong {
  font-size: 1.4rem;
}
.card-desc {
  color: var(--color-muted);
  font-size: 0.9rem;
}
.more {
  margin-top: 2.5rem;
  font-size: 0.9rem;
}
.more a {
  font-weight: 600;
}

@media (max-width: 600px) {
  .greeting {
    margin-left: 0;
  }
}
</style>
