<template>
  <transition name="fade">
    <div v-if="ui.subtitle.user || ui.subtitle.ai || ui.subtitle.thinking" class="subtitle-bar">
      <div v-if="ui.subtitle.thinking" class="think dots"><span></span><span></span><span></span> 正在思考</div>
      <div v-if="ui.subtitle.user" class="line user">🗣️ {{ ui.subtitle.user }}</div>
      <div v-if="ui.subtitle.ai" class="line ai">🤖 {{ ui.subtitle.ai }}</div>
    </div>
  </transition>
</template>

<script setup>
import { useUiStore } from '../stores/ui'
const ui = useUiStore()
</script>

<style scoped>
.subtitle-bar {
  position: fixed;
  left: 50%;
  bottom: calc(env(safe-area-inset-bottom) + 36px);
  transform: translateX(-50%);
  z-index: 1400;
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: min(960px, 88vw);
  pointer-events: none;
}
.line {
  background: rgba(0,0,0,0.7);
  color: #fff;
  padding: 14px 28px;
  border-radius: 18px;
  font-size: var(--fs-lg);
  font-weight: 500;
  text-align: center;
  backdrop-filter: blur(6px);
  animation: pop 0.25s;
}
.line.ai { background: rgba(74,144,217,0.85); }
.think.dots {
  display: flex; align-items: center; justify-content: center; gap: 8px;
  color: #fff; font-size: var(--fs-lg);
}
.dots span { width: 10px; height: 10px; border-radius: 50%; background: #fff; animation: bounce 1s infinite; }
.dots span:nth-child(2) { animation-delay: 0.15s; }
.dots span:nth-child(3) { animation-delay: 0.3s; }
@keyframes bounce {
  0%,60%,100% { transform: translateY(0); opacity: 0.5; }
  30% { transform: translateY(-10px); opacity: 1; }
}
</style>