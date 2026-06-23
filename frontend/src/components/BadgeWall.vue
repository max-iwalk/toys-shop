<template>
  <div class="badge-wall">
    <h3>我的徽章墙</h3>
    <div class="badges">
      <div v-for="b in child.badges" :key="b.code" :class="['badge', { earned: b.earned }]">
        <span class="icon">{{ b.icon }}</span>
        <span class="title">{{ b.title }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useChildStore } from '../stores/child'
const child = useChildStore()
</script>

<style scoped>
.badge-wall { width: 100%; }
h3 { font-size: var(--fs-lg); margin-bottom: 14px; }
.badges { display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: 12px; }
.badge {
  display: flex; flex-direction: column; align-items: center; gap: 6px;
  padding: 14px;
  background: var(--c-card);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  text-align: center;
  opacity: 0.4; filter: grayscale(0.7);
  transition: all var(--t);
}
.badge.earned {
  opacity: 1; filter: none;
  background: linear-gradient(135deg, #fff7d6, #ffe3a3);
  animation: pop 0.4s;
}
.icon { font-size: 2em; }
.title { font-size: 0.85em; font-weight: 600; }
</style>