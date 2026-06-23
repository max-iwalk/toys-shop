<template>
  <div class="treasure" v-if="chests.length">
    <div :class="['chest-icon', { opening }]" @click="open">
      <span :class="['box', { rocking: !opened && !opening, popped: opened }]">{{ boxEmoji }}</span>
      <div v-if="opening" class="rays"><span></span></div>
    </div>
    <div class="caption">
      <template v-if="!opened">今日宝箱 ×{{ chests.length }}<br><small>点击打开，倍数随机</small></template>
      <template v-else>开箱完成 ✨</template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useChildStore } from '../stores/child'
import { useToast } from '../composables/useToast'
import { useUiStore } from '../stores/ui'
import { useSound } from '../composables/useSound'

const child = useChildStore()
const toast = useToast()
const ui = useUiStore()
const sound = useSound()
const opened = ref(false)
const opening = ref(false)
const boxEmoji = computed(() => opening.value ? '💥' : (opened.value ? '🎉' : '🎁'))

const chests = computed(() => child.availableChests)

async function open() {
  if (opened.value || opening.value || chests.value.length === 0) return
  opening.value = true
  sound.listenStart()
  // 等 600ms 让爆开动画跑一遍
  await new Promise(r => setTimeout(r, 600))
  const c = chests.value[0]
  try {
    const res = await child.openChest(c.id)
    opened.value = true
    opening.value = false
    sound.treasure()
    ui.triggerStarPop()
    toast.star(`宝箱开出 ×${res.multiplier}，得 ${res.reward} ⭐`)
    // 星星动画由 SSE 的 stars.awarded 自动触发，这里只播音效+彩带
    if (res.multiplier >= 3) {
      sound.badge()
    }
  } catch (e) {
    opening.value = false
    toast.error(e.response?.data?.error || '宝箱失败')
  }
}
</script>

<style scoped>
.treasure {
  display: flex; flex-direction: column; align-items: center; gap: 8px;
  padding: 20px;
  background: linear-gradient(135deg, #fff3e0, #ffe3b3);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
}
.chest-icon { cursor: pointer; font-size: 3em; position: relative; }
.box.rocking { animation: rock 1s ease-in-out infinite; }
.box.popped { animation: boxPop 0.5s; }
.chest-icon.opening .box { animation: boxShake 0.4s ease-in-out 2; }
.rays {
  position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
  width: 0; height: 0;
}
.rays span {
  position: absolute; width: 80px; height: 4px; background: var(--c-star-glow);
  transform-origin: 0 50%;
  animation: ray 0.6s ease-out forwards;
  box-shadow: 0 0 8px var(--c-star-glow);
}
.rays span:nth-child(1) { transform: rotate(0deg); }
.rays::before, .rays::after {
  content: ''; position: absolute; width: 80px; height: 4px; background: var(--c-star-glow);
  transform-origin: 0 50%; animation: ray 0.6s ease-out forwards;
  box-shadow: 0 0 8px var(--c-star-glow);
}
.rays::before { transform: rotate(72deg); }
.rays::after { transform: rotate(144deg); }
@keyframes ray { 0% { width: 0; opacity: 1; } 100% { width: 80px; opacity: 0; } }
@keyframes rock {
  0%,100% { transform: rotate(-6deg); }
  50% { transform: rotate(6deg); }
}
@keyframes boxShake {
  0%,100% { transform: scale(1) rotate(0); }
  25% { transform: scale(1.2) rotate(-8deg); }
  75% { transform: scale(1.2) rotate(8deg); }
}
@keyframes boxPop {
  0% { transform: scale(0.6); opacity: 0; }
  60% { transform: scale(1.4); opacity: 1; }
  100% { transform: scale(1); opacity: 1; }
}
.caption { text-align: center; font-weight: 600; font-size: 0.95em; color: #9c5a00; }
small { color: var(--c-text-soft); font-weight: 500; }
</style>