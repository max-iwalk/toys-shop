<template>
  <div class="toast-wrap" aria-live="polite">
    <transition-group name="fade">
      <div v-for="t in ui.toasts" :key="t.id" :class="['toast', t.kind]">
        <span class="ico">{{ icon(t.kind) }}</span>
        <span>{{ t.message }}</span>
      </div>
    </transition-group>
  </div>
</template>

<script setup>
import { useUiStore } from '../stores/ui'
const ui = useUiStore()
const icon = (k) => ({ success: '✅', info: '💡', warn: '⚠️', error: '❌', star: '⭐' }[k] || '✨')
</script>

<style scoped>
.toast-wrap {
  position: fixed;
  top: calc(env(safe-area-inset-top) + 24px);
  left: 50%;
  transform: translateX(-50%);
  z-index: 2000;
  display: flex;
  flex-direction: column;
  gap: 12px;
  pointer-events: none;
}
.toast {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 28px;
  border-radius: 999px;
  background: var(--c-card);
  color: var(--c-text);
  box-shadow: var(--shadow-lg);
  font-size: var(--fs-lg);
  font-weight: 600;
  min-width: 280px;
  max-width: 70vw;
  animation: pop 0.3s;
}
.toast.star { background: linear-gradient(135deg, #fff7d6, #ffe3a3); color: #8a5a00; }
.toast.success { background: linear-gradient(135deg, #e6f9ee, #c2f0d4); color: #1e6b3a; }
.toast.error { background: linear-gradient(135deg, #ffe6e3, #fcc5be); color: #a52920; }
.toast .ico { font-size: 1.4em; }
</style>