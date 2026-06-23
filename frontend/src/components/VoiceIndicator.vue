<template>
  <div :class="['voice-indicator', ui.voiceState]" :title="label">
    <span class="ring"></span>
    <span class="emoji">{{ emoji }}</span>
    <span class="text">{{ label }}</span>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useUiStore } from '../stores/ui'
const ui = useUiStore()
const emoji = computed(() => ({
  idle: '🎙️', listening: '👂', thinking: '💭',
  speaking: '🔊', error: '🚫',
}[ui.voiceState] || '🎙️'))
const label = computed(() => ({
  idle: '待机 · 说"你好小智"',
  listening: '在听…',
  thinking: '思考中…',
  speaking: '回答中…',
  error: '语音出错',
}[ui.voiceState] || '待机'))
</script>

<style scoped>
.voice-indicator {
  position: fixed;
  top: calc(env(safe-area-inset-top) + 24px);
  right: 32px;
  z-index: 1500;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 22px;
  border-radius: 999px;
  background: var(--c-card);
  box-shadow: var(--shadow);
  font-size: var(--fs-base);
  font-weight: 600;
}
.voice-indicator .emoji { font-size: 1.4em; }
.voice-indicator.listening { background: #e8f1ff; }
.voice-indicator.thinking { background: #f0e8ff; }
.voice-indicator.speaking { background: #e8fff0; }
.ring {
  width: 12px; height: 12px; border-radius: 50%;
  background: var(--c-text-soft);
}
.listening .ring { background: var(--c-success); animation: pulse 1s infinite; }
.thinking .ring { background: var(--c-accent); animation: pulse 0.7s infinite; }
.speaking .ring { background: var(--c-star); animation: pulse 1.2s infinite; }
@keyframes pulse {
  0%,100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(1.4); }
}
</style>