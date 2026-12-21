<script setup>
import FinMascot from '@/components/common/FinMascot.vue'
</script>

<template>
  <section class="hero">
    <div class="intro">
      <div class="siren">
        <span v-for="n in 3" :key="n" class="wave" :style="{ animationDelay: `${n * 0.6}s` }" />
        <FinMascot size="5rem" class="mascot" />
      </div>

      <p class="tag">AI 금융 문자 지킴이</p>
      <h1>받은 문자, 사기인지<br /><em>핀이가 확인</em>해드려요</h1>
      <p class="desc">
        의심되는 문자를 보내주시면,<br />
        <b>사기 위험도와 대처법</b>을 음성으로 알려드려요!
      </p>
      <div class="actions">
        <RouterLink :to="{ name: 'login' }" class="btn btn-primary">대화 시작하기</RouterLink>
        <RouterLink :to="{ name: 'scam-list' }" class="btn btn-soft">사기 유형 알아보기</RouterLink>
      </div>
    </div>

    <div class="example">
      <p class="example-head">※ 예시 화면이에요</p>

      <div class="chat">
        <div class="row">
          <FinMascot size="2.5rem" />
          <p class="bubble">받은 문자를 붙여넣어 주세요.</p>
        </div>

        <div class="row mine">
          <p class="bubble">[CJ대한통운] 주소지 불명으로 배송 실패. 확인: bit.ly/****</p>
        </div>

        <div class="row">
          <FinMascot size="2.5rem" />
          <div class="bubble">
            <strong class="danger">위험</strong> <strong>택배 사칭 문자예요</strong>
            <ul>
              <li>모르는 단축 링크가 들어 있어요</li>
              <li>링크를 누르지 말고 택배사 앱에서 확인하세요</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.hero {
  position: relative;
  z-index: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6rem;
}
/* 핀이 뒤로 은은하게 번지는 빛 */
.hero::before {
  content: '';
  position: absolute;
  inset: -2rem 0 auto;
  z-index: -1;
  height: 36rem;
  background: radial-gradient(closest-side, #d3e2ff, transparent);
}

/* 소개 */
.intro {
  text-align: center;
}
.siren {
  position: relative;
  display: grid;
  place-items: center;
  width: 6.5rem;
  height: 6.5rem;
  margin: 2.5rem auto 3.25rem;
  border-radius: 50%;
  background: rgb(255 255 255 / 75%);
  box-shadow: 0 12px 32px rgb(49 92 201 / 16%);
}
.mascot {
  position: relative;
  animation: pop 0.7s cubic-bezier(0.34, 1.56, 0.64, 1) both;
}
.wave {
  position: absolute;
  inset: 0;
  border: 2px solid var(--color-primary);
  border-radius: 50%;
  opacity: 0;
  animation: wave 1.8s ease-out 3;
}
.tag {
  margin: 0;
  color: #1d4ed8;
  font-weight: 700;
}
h1 {
  margin: 0.5rem 0 1rem;
  font-size: clamp(2rem, 6vw, 3rem);
  line-height: 1.25;
  letter-spacing: 0.02em;
}
h1 em {
  color: #2f5fe0;
  font-style: normal;
}
.desc {
  margin: 0 0 1.75rem;
  font-size: 1.125rem;
}
.actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.75rem;
}
.btn-primary {
  box-shadow: 0 8px 20px rgb(75 123 245 / 35%);
}
.btn-soft {
  border-color: #c7d8fb;
  background: var(--color-surface);
  color: #1d4ed8;
}

/* 예시 대화 */
.example {
  width: 100%;
  max-width: 640px;
  overflow: hidden;
  border: 1px solid #d5e1fb;
  border-radius: 20px;
  background: var(--color-surface);
  box-shadow: 0 24px 60px rgb(49 92 201 / 14%);
}
.example-head {
  margin: 0;
  padding: 0.75rem 1.5rem;
  border-bottom: 1px solid #d5e1fb;
  background: #f3f7ff;
  color: var(--color-muted);
  font-size: 0.875rem;
}
.chat {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  padding: 1.5rem;
}

/* 대화 한 줄: 기본은 핀이(왼쪽), mine은 나(오른쪽) */
.row {
  display: flex;
  align-items: flex-start;
  gap: 0.5rem;
  animation: appear 0.5s ease-out both;
}
.row:nth-of-type(1) {
  animation-delay: 0.8s;
}
.row:nth-of-type(2) {
  animation-delay: 1.6s;
}
.row:nth-of-type(3) {
  animation-delay: 2.4s;
}
.row.mine {
  justify-content: flex-end;
}
.row img {
  flex-shrink: 0;
}
.bubble {
  max-width: 80%;
  margin: 0;
  padding: 0.75rem 1rem;
  border-radius: 4px 18px 18px;
  background: #dbe7ff;
}
.mine .bubble {
  border-radius: 18px 4px 18px 18px;
  background: var(--color-primary);
  color: white;
}
.bubble ul {
  margin: 0.5rem 0 0;
  padding-left: 1.25rem;
}
.danger {
  padding: 0.2rem 0.7rem;
  border-radius: 999px;
  background: var(--color-danger);
  color: white;
}

@keyframes pop {
  from {
    opacity: 0;
    transform: translateY(20px) scale(0.6);
  }
}
/* 사이렌처럼 퍼지는 물결 (세 번 퍼지고 멈춤) */
@keyframes wave {
  from {
    opacity: 0.6;
    transform: scale(1);
  }
  to {
    opacity: 0;
    transform: scale(2);
  }
}
@keyframes appear {
  from {
    opacity: 0;
    transform: translateY(12px);
  }
}

/* 기기에서 '애니메이션 줄이기'를 켠 사람에게는 움직임 없이 보여줌 */
@media (prefers-reduced-motion: reduce) {
  .mascot,
  .wave,
  .row {
    animation: none;
  }
}
</style>
