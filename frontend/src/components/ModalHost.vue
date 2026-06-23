<template>
  <transition name="fade">
    <div v-if="m" class="modal-mask" @click.self="m.onCancel">
      <div :class="['modal', m.kind]">
        <h2 class="title">{{ m.title }}</h2>
        <p class="msg">{{ m.message }}</p>
        <div class="actions">
          <button class="btn ghost" @click="m.onCancel">{{ m.cancelText }}</button>
          <button :class="['btn', m.kind === 'danger' ? 'danger' : '']" @click="m.onConfirm">{{ m.confirmText }}</button>
        </div>
      </div>
    </div>
  </transition>
</template>

<script setup>
import { computed } from 'vue'
import { useUiStore } from '../stores/ui'
const ui = useUiStore()
const m = computed(() => ui.modal)
</script>

<style scoped>
.modal-mask {
  position: fixed; inset: 0;
  background: rgba(20,30,45,0.55);
  backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center;
  z-index: 2200;
}
.modal {
  background: var(--c-card);
  border-radius: var(--radius);
  padding: clamp(24px, 4vw, 48px);
  min-width: min(480px, 80vw);
  max-width: 800px;
  box-shadow: var(--shadow-lg);
  animation: pop 0.25s;
}
.title { font-size: var(--fs-xl); margin-bottom: 16px; }
.msg { font-size: var(--fs-lg); color: var(--c-text-soft); margin-bottom: 32px; line-height: 1.6; }
.actions { display: flex; gap: 16px; justify-content: flex-end; }
</style>