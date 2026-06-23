<template>
  <div class="toy-lib" v-if="loaded">
    <header class="lib-header">
      <StarBalance />
      <div class="tiers-mini">
        <span v-for="t in data.tiers" :key="t.tier" :class="['tier-pill', { on: t.unlocked }]">
          {{ t.unlocked ? '🌟' : '🔒' }} {{ t.title }}
        </span>
      </div>
    </header>

    <section class="block" v-if="data.limited.length">
      <h2>✨ 限定玩具 · 错过就没了！</h2>
      <div class="grid limited">
        <ToyCard v-for="t in data.limited" :key="t.id" :toy="t" :lim="true" />
      </div>
    </section>

    <section class="block">
      <h2>📚 我的玩具库（{{ data.toys.length }}件可兑换）</h2>
      <div class="grid">
        <ToyCard v-for="(t, idx) in data.toys" :key="t.id" :toy="t"
                 :locked="false" :data-nav="`toy-card-${idx}`" />
      </div>
      <p v-if="data.toys.length === 0" class="empty">还没有解锁的玩具，多打卡攒星星吧 ⭐</p>
    </section>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { childApi_ } from '../api/child'
import StarBalance from '../components/StarBalance.vue'
import ToyCard from '../components/ToyCard.vue'

const loaded = ref(false)
const data = ref({ toys: [], limited: [], tiers: [], total_stars: 0 })

onMounted(async () => {
  data.value = await childApi_.toys()
  loaded.value = true
})
</script>

<style scoped>
.toy-lib { padding: clamp(16px, 3vw, 40px); max-width: 1400px; margin: 0 auto; display: flex; flex-direction: column; gap: var(--gap); }
.lib-header { display: flex; flex-direction: column; align-items: center; gap: 16px; }
.tiers-mini { display: flex; flex-wrap: wrap; gap: 10px; justify-content: center; }
.tier-pill { padding: 6px 16px; background: #eef2f7; border-radius: 999px; font-size: 0.95em; color: var(--c-text-soft); }
.tier-pill.on { background: linear-gradient(135deg, #fff7d6, #ffe3a3); color: #8a5a00; font-weight: 700; }
.block h2 { font-size: var(--fs-xl); margin-bottom: 12px; padding-left: 8px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: var(--gap); }
.grid.limited .card-x { background: linear-gradient(135deg, #fff3e0, #ffe3b3); }
.empty { text-align: center; padding: 60px; color: var(--c-text-soft); font-size: var(--fs-lg); }
</style>