<template>
  <div class="growth-tree">
    <h3>成长树 🌳</h3>
    <div class="tiers">
      <div v-for="t in child.tiers" :key="t.tier" :class="['tier', { unlocked: t.unlocked }]">
        <span class="icon">{{ t.unlocked ? '🌟' : '🔒' }}</span>
        <div class="info">
          <div class="title">{{ t.title || `等级 ${t.tier}` }}</div>
          <div class="progress" v-if="!t.unlocked">
            <div class="bar" :style="{ width: t.progress_pct + '%' }"></div>
          </div>
          <div class="req" v-if="!t.unlocked">再攒 {{ t.stars_required - child.totalStars }} ⭐ 解锁</div>
          <div class="req" v-else>已解锁 ✨</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useChildStore } from '../stores/child'
const child = useChildStore()
</script>

<style scoped>
.growth-tree { padding: var(--gap); }
h3 { font-size: var(--fs-lg); margin-bottom: 12px; }
.tiers { display: flex; flex-direction: column; gap: 14px; }
.tier {
  display: flex; align-items: center; gap: 16px;
  padding: 14px 18px;
  background: var(--c-card);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  transition: transform var(--t-fast);
}
.tier.unlocked { background: linear-gradient(135deg, #fff7d6, #ffe3a3); }
.icon { font-size: 1.8em; }
.info { flex: 1; }
.title { font-weight: 700; font-size: 1.05em; }
.progress { margin-top: 6px; height: 8px; background: #e0e6ef; border-radius: 4px; overflow: hidden; }
.bar { height: 100%; background: linear-gradient(90deg, var(--c-primary), var(--c-accent)); border-radius: 4px; transition: width var(--t); }
.req { margin-top: 4px; font-size: 0.85em; color: var(--c-text-soft); }
.unlocked .req { color: #8a5a00; font-weight: 600; }
</style>