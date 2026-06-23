<template>
  <div class="confetti-host" aria-hidden="true">
    <transition-group name="fall">
      <div v-for="s in confetti" :key="s.id" class="piece" :style="s.style"></div>
    </transition-group>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useUiStore } from '../stores/ui'

const ui = useUiStore()
const confetti = ref([])
const COLORS = ['#4a90d9', '#7b68ee', '#f5a623', '#27ae60', '#e74c3c', '#ff7eb6']
let _id = 0
let _lastTrigger = 0

function trigger() {
  // 节流防过度（每 800ms 一次）
  const now = Date.now()
  if (now - _lastTrigger < 800) return
  _lastTrigger = now
  const pieces = []
  for (let i = 0; i < 28; i++) {
    const x = Math.random() * 100
    const delay = Math.random() * 0.3
    const dur = 1.6 + Math.random() * 0.8
    pieces.push({
      id: ++_id,
      style: {
        left: x + 'vw',
        background: COLORS[i % COLORS.length],
        animationDelay: delay + 's',
        animationDuration: dur + 's',
        transform: `rotate(${Math.random()*360}deg)`,
      },
    })
  }
  confetti.value.push(...pieces)
  const ids = pieces.map(p => p.id)
  setTimeout(() => {
    confetti.value = confetti.value.filter(p => !ids.includes(p.id))
  }, 2600)
}

// 监听 SSE 的红色 badge.unlocked / stars.awarded 大额 / redemption.created → 出彩带
import { watch } from 'vue'
watch(() => ui.starPop, () => trigger())
</script>

<style scoped>
.confetti-host {
  position: fixed; inset: 0; pointer-events: none; z-index: 1900; overflow: hidden;
}
.piece {
  position: absolute; top: -24px;
  width: 12px; height: 18px; border-radius: 3px;
  animation: fall-fn linear forwards;
}
@keyframes fall-fn {
  0% { transform: translateY(-20px) rotate(0); opacity: 1; }
  100% { transform: translateY(110vh) rotate(720deg); opacity: 0.9; }
}
</style>