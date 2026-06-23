<template>
  <div class="streak-ribbon" v-if="child.streaks?.length || child.today.streaks?.length">
    <div v-for="s in (child.today.streaks || child.streaks)" :key="s.habit_id" class="chip">
      <span class="ico">{{ s.icon || '🔥' }}</span>
      <span class="num">{{ s.current_streak }}天</span>
      <span v-if="s.shields_remaining > 0" class="shield">🛡️{{ s.shields_remaining }}</span>
    </div>
  </div>
</template>

<script setup>
import { useChildStore } from '../stores/child'
const child = useChildStore()
</script>

<style scoped>
.streak-ribbon { display: flex; flex-wrap: wrap; gap: 12px; justify-content: center; }
.chip {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 8px 18px;
  background: linear-gradient(135deg, #fff3e0, #ffe0b3);
  border-radius: 999px;
  font-weight: 700; color: #9c5a00;
}
.ico { font-size: 1.1em; }
.shield { color: var(--c-accent); font-size: 0.85em; }
</style>