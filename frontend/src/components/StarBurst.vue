<template>
  <div class="star-burst-host" aria-hidden="true">
    <transition-group name="pop">
      <div v-for="s in sparks" :key="s.id" class="star" :style="s.style">⭐</div>
    </transition-group>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useUiStore } from '../stores/ui'
import { useSound } from '../composables/useSound'
const ui = useUiStore()
const sound = useSound()
const sparks = ref([])
let sid = 0

watch(() => ui.starPop, () => {
  // 触发飞溅 8-12 颗星
  const n = 8 + Math.floor(Math.random() * 4)
  for (let i = 0; i < n; i++) {
    const angle = (Math.PI * 2 * i) / n + Math.random() * 0.3
    const dist = 120 + Math.random() * 80
    const x = Math.cos(angle) * dist
    const y = Math.sin(angle) * dist - 40 // 略向上
    const id = ++sid
    sparks.value.push({ id, style: {
      transform: `translate(${x}px, ${y}px) scale(${0.8 + Math.random()*0.6})`,
      fontSize: `${1.2 + Math.random()*1.6}em`,
    }})
    setTimeout(() => {
      const idx = sparks.value.findIndex(s => s.id === id)
      if (idx >= 0) sparks.value.splice(idx, 1)
    }, 1100)
  }
  sound.star()
})
</script>

<style scoped>
.star-burst-host {
  position: fixed; inset: 0; pointer-events: none; z-index: 1800;
  display: flex; align-items: center; justify-content: center;
}
.star {
  position: absolute;
  transition: transform 1s cubic-bezier(0.2,0.7,0.3,1), opacity 1s;
  filter: drop-shadow(0 0 6px var(--c-star-glow));
}
.pop-enter-active { animation: star-burst 0.3s; }
</style>