<template>
  <transition name="celebrate">
    <div v-if="active" class="celebrate-overlay" @click="dismiss">
      <div class="celebrate-box">
        <div class="emoji" :style="{ animationDelay: '0.15s' }">{{ data.emoji }}</div>
        <h2 class="title">{{ data.title }}</h2>
        <p class="desc">{{ data.desc }}</p>
        <button class="btn" @click="dismiss">{{ data.btn || '继续赚星星 🌟' }}</button>
      </div>
      <div class="hint">点任意处关闭</div>
    </div>
  </transition>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useUiStore } from '../stores/ui'

const ui = useUiStore()
const active = ref(false)
const data = ref({ emoji: '🎉', title: '', desc: '' })
let pulse = null

function show(payload) {
  data.value = payload
  active.value = true
  clearTimeout(pulse)
  pulse = setTimeout(() => { active.value = false }, 6000) // 6s 自动消失
}
function dismiss() {
  active.value = false
  clearTimeout(pulse)
}

function onBadge(e) {
  const { title, icon } = JSON.parse(e.data)
  show({ emoji: icon || '🏅', title: '徽章解锁！', desc: `获得新成就：${title}` })
}
function onRedeem(e) {
  const { toy_name } = JSON.parse(e.data)
  show({ emoji: '🎁', title: '兑换成功！', desc: `${toy_name} 已锁定，找爸爸妈妈去领奖` })
}

onMounted(() => {
  // 监听手动派发的庆祝事件（由 useSSE 或 UI 操作触发）
  document.addEventListener('celebrate:badge', onBadgeDoc)
  document.addEventListener('celebrate:redeem', onRedeemDoc)
})
function onBadgeDoc(e) { show({ emoji: e.detail.icon || '🏅', title: '徽章解锁', desc: e.detail.title }) }
function onRedeemDoc(e) { show({ emoji: '🎁', title: '兑换成功', desc: e.detail.toy_name ? `${e.detail.toy_name} 已锁定` : '玩具已锁定' }) }

onUnmounted(() => {
  document.removeEventListener('celebrate:badge', onBadgeDoc)
  document.removeEventListener('celebrate:redeem', onRedeemDoc)
})
</script>

<style scoped>
.celebrate-overlay {
  position: fixed; inset: 0; z-index: 2400;
  background: radial-gradient(circle at center, rgba(73, 51, 12, 0.4) 0%, rgba(20, 30, 45, 0.7) 100%);
  backdrop-filter: blur(8px);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  cursor: pointer;
}
.celebrate-box {
  background: linear-gradient(135deg, #fff7d6, #ffe3a3);
  padding: clamp(40px, 6vw, 80px) clamp(40px, 8vw, 120px);
  border-radius: var(--radius);
  box-shadow: var(--shadow-lg);
  text-align: center;
  animation: popin 0.5s cubic-bezier(0.18, 0.89, 0.32, 1.28);
}
.emoji {
  font-size: 6em;
  animation: bounce-emoji 0.8s ease-in-out;
  filter: drop-shadow(0 0 20px var(--c-star-glow));
}
.title { font-size: var(--fs-2xl); color: #8a5a00; margin: 16px 0 12px; }
.desc { font-size: var(--fs-lg); color: #a06c00; margin-bottom: 32px; }
.hint { position: absolute; bottom: 32px; color: rgba(255,255,255,0.7); font-size: var(--fs-base); }
.celebrate-enter-active, .celebrate-leave-active { transition: opacity var(--t); }
.celebrate-enter-from, .celebrate-leave-to { opacity: 0; }
@keyframes popin {
  0% { transform: scale(0.5); opacity: 0; }
  100% { transform: scale(1); opacity: 1; }
}
@keyframes bounce-emoji {
  0% { transform: scale(0.2) translateY(40px); opacity: 0; }
  60% { transform: scale(1.3) translateY(-20px); opacity: 1; }
  100% { transform: scale(1) translateY(0); opacity: 1; }
}
</style>