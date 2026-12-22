<script setup>
import { onBeforeUnmount, onMounted, ref, useTemplateRef, watch } from 'vue'
import { useRoute } from 'vue-router'

// 메뉴가 화면보다 길면 줄을 바꾸지 않고 화살표로 옆으로 넘김 (손가락으로 밀어도 됨)
const route = useRoute()
const scroller = useTemplateRef('scroller')
const canPrev = ref(false)
const canNext = ref(false)
let observer

function update() {
  const { scrollLeft, clientWidth, scrollWidth } = scroller.value
  canPrev.value = scrollLeft > 1
  canNext.value = scrollLeft + clientWidth < scrollWidth - 1
}

function move(direction) {
  scroller.value.scrollBy({
    left: direction * scroller.value.clientWidth * 0.6,
    behavior: 'smooth',
  })
}

// 현재 메뉴가 가려져 있으면 보이도록 가운데로 옮김
function showCurrent() {
  // 탭은 주소의 ?뒤만 달라 모두 router-link-active가 붙으므로 .selected를 먼저 찾음
  const el =
    scroller.value.querySelector('.selected') ?? scroller.value.querySelector('.router-link-active')
  if (el)
    scroller.value.scrollLeft = el.offsetLeft - (scroller.value.clientWidth - el.offsetWidth) / 2
}

onMounted(() => {
  showCurrent()
  // 화면 크기, 큰 글씨, 로그인 여부로 길이가 바뀔 때마다 화살표를 다시 계산
  observer = new ResizeObserver(update)
  observer.observe(scroller.value)
  observer.observe(scroller.value.firstElementChild)
})
onBeforeUnmount(() => observer.disconnect())
watch(() => route.fullPath, showCurrent, { flush: 'post' })
</script>

<template>
  <div class="scroll-row">
    <div
      ref="scroller"
      class="scroller"
      :class="{ 'fade-prev': canPrev, 'fade-next': canNext }"
      @scroll="update"
    >
      <slot />
    </div>
    <button
      v-if="canPrev"
      type="button"
      class="arrow prev"
      aria-label="이전 메뉴"
      @click="move(-1)"
    />
    <button
      v-if="canNext"
      type="button"
      class="arrow next"
      aria-label="다음 메뉴"
      @click="move(1)"
    />
  </div>
</template>

<style scoped>
.scroll-row {
  position: relative;
  min-width: 0;
}
/* 안쪽 여백은 메뉴의 그림자와 테두리가 잘리지 않게 하기 위함 */
.scroller {
  position: relative;
  margin: -0.5rem -0.25rem;
  padding: 0.5rem 0.25rem;
  overflow-x: auto;
  scroll-padding-inline: 3rem;
  scrollbar-width: none;
  /* 화살표가 있는 쪽 끝을 투명하게 하여 메뉴와 겹쳐 보이지 않게 함 */
  --prev: 0rem;
  --next: 0rem;
  mask-image: linear-gradient(
    to right,
    transparent var(--prev),
    black calc(var(--prev) * 1.4),
    black calc(100% - var(--next) * 1.4),
    transparent calc(100% - var(--next))
  );
}
.fade-prev {
  --prev: 2.5rem;
}
.fade-next {
  --next: 2.5rem;
}
.scroller > :deep(*) {
  width: max-content;
  min-width: 100%;
  flex-wrap: nowrap;
  white-space: nowrap;
}
.arrow {
  position: absolute;
  top: 50%;
  display: grid;
  place-items: center;
  width: 2rem;
  height: 2rem;
  padding: 0;
  border: 1px solid var(--color-muted);
  border-radius: 50%;
  background: var(--color-surface);
  color: var(--color-text);
  transform: translateY(-50%);
}
.arrow:hover {
  border-color: var(--color-primary);
  color: var(--color-primary);
}
.arrow::before {
  content: '';
  width: 0.5rem;
  height: 0.5rem;
  border-top: 2px solid currentColor;
  border-right: 2px solid currentColor;
}
.next {
  right: 0;
}
.next::before {
  transform: translateX(-0.125rem) rotate(45deg);
}
.prev {
  left: 0;
}
.prev::before {
  transform: translateX(0.125rem) rotate(-135deg);
}
</style>
