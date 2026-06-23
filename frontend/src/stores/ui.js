import { defineStore } from 'pinia'
import { ref, readonly } from 'vue'

let _id = 0

export const useUiStore = defineStore('ui', () => {
  const toasts = ref([])
  const modal = ref(null) // { title, message, onConfirm, confirmText, cancelText, kind }
  const subtitle = ref({ user: '', ai: '', thinking: false })
  const voiceState = ref('idle') // idle | listening | thinking | speaking | error
  const starPop = ref(0) // 触发星星飞溅动画的递增计数

  function toast(message, kind = 'info', duration = 2600) {
    const id = ++_id
    toasts.value.push({ id, message, kind })
    setTimeout(() => dismiss(id), duration)
    return id
  }
  function dismiss(id) {
    const i = toasts.value.findIndex(t => t.id === id)
    if (i >= 0) toasts.value.splice(i, 1)
  }

  function confirm(opts) {
    return new Promise((resolve) => {
      modal.value = {
        title: opts.title || '确认',
        message: opts.message,
        confirmText: opts.confirmText || '确定',
        cancelText: opts.cancelText || '取消',
        kind: opts.kind || 'primary',
        onConfirm: () => { close(); resolve(true) },
        onCancel: () => { close(); resolve(false) },
      }
    })
  }
  function close() { modal.value = null }

  function setSubtitle({ user, ai, thinking }) {
    if (user !== undefined) subtitle.value.user = user
    if (ai !== undefined) subtitle.value.ai = ai
    if (thinking !== undefined) subtitle.value.thinking = thinking
  }

  function setVoice(state) { voiceState.value = state }

  function triggerStarPop() { starPop.value++ }

  return {
    toasts, modal: readonly(modal), subtitle, voiceState, starPop,
    toast, dismiss, confirm, close,
    setSubtitle, setVoice, triggerStarPop,
  }
})