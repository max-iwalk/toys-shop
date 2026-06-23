<template>
  <div class="task-wall">
    <h2 class="wall-title">今日任务 · 一键打卡赚星星</h2>
    <div class="grid">
      <button
        v-for="h in child.habits"
        :key="h.habit_id"
        :class="['task-card', { done: h.done_today, se: h.current_streak >= 3 }]"
        :disabled="h.done_today && h.status === 'approved'"
        @click="onCheckin(h)"
      >
        <div class="icon">{{ h.icon || '✅' }}</div>
        <div class="info">
          <div class="title">{{ h.title }}</div>
          <div class="meta">
            <span class="stars">⭐ {{ h.stars }}</span>
            <span v-if="h.current_streak > 0" class="streak">🔥{{ h.current_streak }}连胜</span>
          </div>
          <div v-if="h.done_today" class="done-tag">{{ h.status === 'pending' ? '家长审核中…' : '已完成 ✅' }}</div>
        </div>
      </button>
    </div>
  </div>
</template>

<script setup>
import { useChildStore } from '../stores/child'
import { useToast } from '../composables/useToast'
import { useUiStore } from '../stores/ui'
import { useSound } from '../composables/useSound'
const child = useChildStore()
const toast = useToast()
const ui = useUiStore()
const sound = useSound()

async function onCheckin(h) {
  if (h.done_today) return
  try {
    const res = await child.doCheckin(h.habit_id)
    if (res.status === 'approved') {
      sound.checkin()
      ui.triggerStarPop()
      toast.star(`打卡成功！获得 ${res.awarded} ⭐`)
      if (res.used_shield) toast.info('🛡️ 用了一枚护盾保住连胜')
      if (res.awarded >= 5) {
        // 大额颁发：彩带+徽章弹窗（如果触发新徽章由 SSE 处理；这里手动触发彩带）
        sound.badge()
      }
    } else {
      toast.info('已记录，等家长审核 ✨')
    }
  } catch (e) {
    const msg = e.response?.data?.error || '打卡失败'
    toast.error(msg)
  }
}
</script>

<style scoped>
.wall-title {
  font-size: var(--fs-xl);
  margin-bottom: var(--gap);
  color: var(--c-text);
  text-align: center;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: var(--gap);
}
.task-card {
  display: flex; align-items: center; gap: 16px;
  padding: 22px 24px;
  background: var(--c-card);
  border: 2px solid transparent;
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  text-align: left;
  transition: transform var(--t-fast), box-shadow var(--t-fast), background var(--t-fast);
}
.task-card:hover:not(:disabled) { transform: translateY(-4px); box-shadow: var(--shadow-lg); }
.task-card.done { background: #f3fbf5; border-color: #c8e8d2; }
.task-card.se::after {
  content: '⚡'; position: absolute; top: 8px; right: 14px; font-size: 1.2em;
}
.task-card { position: relative; }
.task-card:disabled { opacity: 0.75; }
.icon { font-size: 2.2em; }
.info { flex: 1; }
.title { font-size: var(--fs-lg); font-weight: 700; margin-bottom: 6px; }
.meta { font-size: 0.95em; color: var(--c-text-soft); display: flex; gap: 14px; }
.stars { color: var(--c-star); font-weight: 700; }
.streak { color: #e67e22; font-weight: 700; }
.done-tag { margin-top: 6px; color: var(--c-success); font-weight: 600; }
</style>