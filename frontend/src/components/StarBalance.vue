<template>
  <div class="star-balance">
    <span class="emoji">⭐</span>
    <span class="count">{{ child.totalStars }}</span>
    <span class="label">星</span>
  </div>
</template>

<script setup>
import { useChildStore } from '../stores/child'
const child = useChildStore()
</script>

<style scoped>
.star-balance {
  display: inline-flex; align-items: baseline; gap: 8px;
  padding: 10px 24px;
  background: linear-gradient(135deg, #fff7d6, #ffe3a3);
  border-radius: 999px;
  box-shadow: var(--shadow);
  animation: pop 0.4s;
}
.emoji { font-size: 1.4em; filter: drop-shadow(0 0 4px var(--c-star-glow)); }
.count {
  font-size: var(--fs-2xl);
  font-weight: 800;
  color: #8a5a00;
  letter-spacing: 1px;
}
.label { font-size: var(--fs-base); color: #8a5a00; font-weight: 600; }
</style>