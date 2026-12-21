<script setup>
import mascot from '@/assets/mascot.png'

defineProps({ size: { type: String, default: '2rem' } })
</script>

<template>
  <img :src="mascot" alt="핀이" :style="{ width: size, height: size }" />
</template>
