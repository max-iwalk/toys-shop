<template>
  <div class="child-home" v-if="loaded">
    <header class="topbar">
      <div class="welcome">
        <span class="avatar">{{ child.childAvatar }}</span>
        <div>
          <div class="hi">{{ child.childName }} · {{ child.childGrade }}年级</div>
          <div class="subhi">{{ greeting }}，今天打卡赚星星吧！</div>
        </div>
      </div>
      <StarBalance />
    </header>

    <StreakRibbon class="streaks" />

    <TodaysTaskWall class="tasks-section" />

    <section class="two-col">
      <div v-if="child.availableChests.length" class="col-left">
        <TreasureChest />
      </div>
      <div class="col-right">
        <GrowthTree />
      </div>
    </section>

    <section class="toy-section">
      <div class="sec-header">
        <h2>🎁 玩具库</h2>
        <router-link to="/toys" class="more">看看有什么 →</router-link>
      </div>
      <div class="toy-preview" v-if="toysSummary">
        <div class="hint">已解锁 {{ toysSummary.unlockedTiers }} / {{ toysSummary.totalTiers }} 个等级 · 共 {{ toysSummary.visible }} 件玩具等你挑</div>
      </div>
    </section>

    <BadgeWall class="badge-section" />

    <div class="entries">
      <router-link to="/admin" class="parent-entry">家长管理</router-link>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useChildStore } from '../stores/child'
import StarBalance from '../components/StarBalance.vue'
import StreakRibbon from '../components/StreakRibbon.vue'
import TodaysTaskWall from '../components/TodaysTaskWall.vue'
import TreasureChest from '../components/TreasureChest.vue'
import GrowthTree from '../components/GrowthTree.vue'
import BadgeWall from '../components/BadgeWall.vue'
import { childApi_ } from '../api/child'

const child = useChildStore()
const loaded = ref(false)
const toysSummary = ref(null)

const greeting = computed(() => {
  const h = new Date().getHours()
  return h < 11 ? '早上好' : h < 14 ? '中午好' : h < 18 ? '下午好' : '晚上好'
})

onMounted(async () => {
  await child.refreshAll()
  try {
    const data = await childApi_.toys()
    const totalTiers = data.tiers.length
    const unlockedTiers = data.tiers.filter(t => t.unlocked).length
    toysSummary.value = { visible: data.toys.length, totalTiers, unlockedTiers }
  } catch (e) { /* ignore */ }
  loaded.value = true
})
</script>

<style scoped>
.child-home {
  padding: clamp(16px, 3vw, 40px);
  max-width: 1400px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: var(--gap);
}
.topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--gap);
  flex-wrap: wrap;
}
.welcome { display: flex; align-items: center; gap: 16px; }
.avatar { font-size: 3em; }
.hi { font-size: var(--fs-xl); font-weight: 700; }
.subhi { font-size: var(--fs-base); color: var(--c-text-soft); }
.streaks { padding: 6px 0; }
.tasks-section { padding-top: var(--gap); }
.two-col { display: grid; grid-template-columns: minmax(280px, 1fr) 2fr; gap: var(--gap); }
.col-right { display: flex; flex-direction: column; }
.toy-section { background: var(--c-card); border-radius: var(--radius); padding: var(--gap); box-shadow: var(--shadow); }
.sec-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.sec-header h2 { font-size: var(--fs-xl); }
.more { color: var(--c-primary); font-size: var(--fs-base); font-weight: 600; }
.hint { color: var(--c-text-soft); font-size: var(--fs-base); }
.badge-section { background: var(--c-card); border-radius: var(--radius); padding: var(--gap); box-shadow: var(--shadow); }
.entries { display: flex; justify-content: center; padding: var(--gap) 0; }
.parent-entry {
  font-size: 0.85em; color: var(--c-text-soft);
  text-decoration: underline;
  padding: 8px 14px;
  opacity: 0.7;
}
.parent-entry:hover { opacity: 1; color: var(--c-primary); }
</style>