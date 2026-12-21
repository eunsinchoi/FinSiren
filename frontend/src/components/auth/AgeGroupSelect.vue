<script setup>
const model = defineModel({ type: String, default: '' })

// value는 서버가 받는 값과 같아야 함
const options = [
  { value: '10대', label: '10대' },
  { value: '20대', label: '20대' },
  { value: '30대', label: '30대' },
  { value: '40대', label: '40대' },
  { value: '50대', label: '50대' },
  { value: '60대 이상', label: '60대 이상' },
  { value: '', label: '선택 안 함' },
]
</script>

<template>
  <fieldset>
    <legend>연령대 (선택)</legend>
    <label v-for="option in options" :key="option.value">
      <input v-model="model" type="radio" name="age-group" :value="option.value" />
      {{ option.label }}
    </label>
    <p>※ 60대 이상을 고르면 큰 글씨 모드가 자동으로 켜져요</p>
  </fieldset>
</template>

<style scoped>
fieldset {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1rem;
  margin: 0;
  padding: 0;
  border: none;
}
legend {
  margin-bottom: 0.5rem;
  font-weight: 700;
}
p {
  flex-basis: 100%;
  margin: 0;
  color: var(--color-muted);
  font-size: 0.875rem;
}
</style>
