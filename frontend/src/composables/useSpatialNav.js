// 空间导航：方向键 ↑↓←→/Enter 在 .nav-item 间移动焦点。
// 也是语音指令的导航底座。
import { ref } from 'vue'

export function useSpatialNav() {
  const items = ref([])
  const currentIndex = ref(-1)

  function register(el) {
    if (el && !items.value.includes(el)) items.value.push(el)
  }
  function unregister(el) {
    const i = items.value.indexOf(el)
    if (i >= 0) items.value.splice(i, 1)
  }

  function focus(idx) {
    if (items.value.length === 0) return
    const next = (idx + items.value.length) % items.value.length
    currentIndex.value = next
    const el = items.value[next]
    if (el) {
      el.focus?.()
      el.scrollIntoView?.({ block: 'nearest' })
    }
  }

  function onKeydown(e) {
    const map = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }
    if (e.key in map) { e.preventDefault(); focus(currentIndex.value + map[e.key]) }
    else if (e.key === 'Enter' || e.key === ' ') {
      const el = items.value[currentIndex.value]
      if (el) el.click?.()
    }
  }

  return { items, currentIndex, register, unregister, focus, onKeydown }
}

// 语音指令执行底座（voiceCommands 通过这些函数间接控制 UI）
export const navActions = {
  nextTab: () => document.dispatchEvent(new CustomEvent('voice:tab', { detail: 'next' })),
  prevTab: () => document.dispatchEvent(new CustomEvent('voice:tab', { detail: 'prev' })),
  goHome: () => location.hash = '#/',
  goDetail: (id) => location.hash = `#/toy/${id}`,
  back: () => history.back(),
  openFirstToy: () => document.querySelector('[data-nav="toy-card-0"]')?.click(),
  triggerStarBurst: () => document.dispatchEvent(new CustomEvent('voice:star-burst')),
}