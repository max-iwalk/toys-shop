<template>
  <div :class="['toy-card', { limited: lim }]" @click="goToDetail">
    <div class="card-image">
      <img :src="toy.image" :alt="toy.name" loading="lazy" @error="onErr" referrerpolicy="no-referrer" />
      <span v-if="lim" class="lim-badge">✨限制</span>
      <span v-if="locked" class="lock-overlay">🔒未解锁</span>
    </div>
    <div class="card-body">
      <h3 class="card-title">{{ toy.name }}</h3>
      <div class="card-meta">
        <span class="pill">{{ toy.grade }}年级</span>
        <span v-if="toy.difficulty" class="pill">{{ toy.difficulty }}</span>
      </div>
      <div class="card-price">
        <span class="star">⭐</span>
        <span class="num">{{ toy.points_cost }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
const props = defineProps({
  toy: Object, lim: Boolean, locked: Boolean,
})
const router = useRouter()
function goToDetail() { if (!props.locked) router.push(`/toy/${props.toy.id}`) }
function onErr(e) { e.target.style.display = 'none' }
</script>

<style scoped>
.toy-card {
  background: var(--c-card);
  border-radius: var(--radius);
  overflow: hidden;
  cursor: pointer;
  box-shadow: var(--shadow);
  transition: transform var(--t-fast), box-shadow var(--t-fast);
}
.toy-card:hover { transform: translateY(-4px); box-shadow: var(--shadow-lg); }
.toy-card.limited { background: linear-gradient(135deg, #fff3e0, #ffe3b3); }
.card-image {
  height: 200px; position: relative;
  background: #f8f9fa;
  display: flex; align-items: center; justify-content: center; overflow: hidden;
}
.card-image img { max-width: 90%; max-height: 90%; object-fit: contain; }
.lim-badge {
  position: absolute; top: 10px; left: 10px;
  background: #e67e22; color: #fff; font-size: 0.85em; font-weight: 700;
  padding: 4px 10px; border-radius: 999px;
}
.lock-overlay {
  position: absolute; inset: 0;
  background: rgba(50,60,80,0.7); color: #fff;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.4em; font-weight: 700;
  backdrop-filter: blur(2px);
}
.card-body { padding: 16px; }
.card-title {
  font-size: var(--fs-base); font-weight: 700; margin-bottom: 8px;
  color: var(--c-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.card-meta { display: flex; gap: 6px; margin-bottom: 10px; flex-wrap: wrap; }
.card-price { display: flex; align-items: baseline; gap: 6px; }
.star { font-size: 1.3em; filter: drop-shadow(0 0 4px var(--c-star-glow)); }
.num { font-size: var(--fs-xl); color: #b78a00; font-weight: 800; }
</style>