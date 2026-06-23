import { useUiStore } from '../stores/ui'
import { useChildStore } from '../stores/child'
import { useSound } from './useSound'

let _es = null
let _started = false

export function useSSE() {
  const ui = useUiStore()
  const child = useChildStore()
  const sound = useSound()

  function start() {
    if (_started) return
    _started = true
    try {
      _es = new EventSource('/api/ai/stream')
      _es.addEventListener('subtitle.user', (e) => {
        const { text } = JSON.parse(e.data)
        ui.setSubtitle({ user: text, thinking: false })
      })
      _es.addEventListener('subtitle.ai', (e) => {
        const { text } = JSON.parse(e.data)
        ui.setSubtitle({ ai: text })
      })
      _es.addEventListener('ai.thinking', () => {
        ui.setSubtitle({ thinking: true })
        ui.setVoice('thinking')
      })
      _es.addEventListener('ai.listening', () => {
        ui.setVoice('listening')
      })
      _es.addEventListener('ai.speaking', () => {
        ui.setVoice('speaking')
      })
      _es.addEventListener('stars.awarded', (e) => {
        const { count, source } = JSON.parse(e.data)
        ui.triggerStarPop()
        ui.star(`收到 ${count} 颗星星 ⭐`)
        sound.star()
        if (count >= 5) {
          // 大额发星触发踩彩带（ConfettiRain 监听 starPop）
        }
        child.loadProfile()
        child.loadToday()
      })
      _es.addEventListener('badge.unlocked', (e) => {
        const { code, title, icon } = JSON.parse(e.data)
        ui.toast(`徽章解锁：${icon} ${title}`, 'star', 4000)
        sound.badge()
        ui.triggerStarPop() // 触发彩带
        document.dispatchEvent(new CustomEvent('celebrate:badge', { detail: { title, icon } }))
        child.loadBadges()
      })
      _es.addEventListener('redemption.created', (e) => {
        const { toy_name } = JSON.parse(e.data)
        ui.toast(`兑换成功：${toy_name},找爸爸/妈妈领取`, 'success', 4000)
        sound.redeem()
        ui.triggerStarPop()
        document.dispatchEvent(new CustomEvent('celebrate:redeem', { detail: { toy_name } }))
        child.refreshAll()
      })
      _es.addEventListener('checkin.recorded', () => {
        child.loadToday()
      })
      _es.onerror = () => { /* 自动重连 */ }
    } catch (e) {
      console.warn('SSE 不可用', e)
    }
  }

  function stop() {
    if (_es) { _es.close(); _es = null }
    _started = false
  }

  return { start, stop }
}