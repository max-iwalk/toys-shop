let _ctx = null
let _enabled = true

export function useSound() {
  function ctx() {
    if (!_ctx) {
      try { _ctx = new (window.AudioContext || window.webkitAudioContext)() }
      catch (e) { _ctx = null }
    }
    return _ctx
  }

  function tone(freq, dur = 0.15, type = 'sine', vol = 0.18, ramp = true) {
    if (!_enabled) return
    const ac = ctx()
    if (!ac) return
    const osc = ac.createOscillator()
    const gain = ac.createGain()
    osc.type = type
    osc.frequency.setValueAtTime(freq, ac.currentTime)
    gain.gain.setValueAtTime(vol, ac.currentTime)
    if (ramp) gain.gain.exponentialRampToValueAtTime(0.001, ac.currentTime + dur)
    osc.connect(gain).connect(ac.destination)
    osc.start()
    osc.stop(ac.currentTime + dur)
  }

  return {
    setEnabled(v) { _enabled = v },
    isEnabled() { return _enabled },
    // 各种音效预设
    checkin() {
      tone(523, 0.1, 'sine'); setTimeout(() => tone(784, 0.15, 'sine'), 90)
    },
    star() {
      tone(880, 0.08, 'triangle')
      setTimeout(() => tone(1175, 0.08, 'triangle'), 70)
      setTimeout(() => tone(1568, 0.18, 'triangle'), 140)
    },
    treasure() {
      tone(392, 0.12, 'square', 0.12)
      setTimeout(() => tone(523, 0.12, 'square', 0.12), 100)
      setTimeout(() => tone(880, 0.25, 'triangle'), 200)
      setTimeout(() => tone(1046, 0.4, 'sine', 0.18), 280)
    },
    badge() {
      tone(659, 0.1, 'sawtooth', 0.1)
      setTimeout(() => tone(880, 0.1, 'sawtooth', 0.1), 80)
      setTimeout(() => tone(1046, 0.3, 'sine'), 160)
      setTimeout(() => tone(1318, 0.5, 'sine', 0.16), 240)
    },
    redeem() {
      tone(523, 0.1, 'sine')
      setTimeout(() => tone(659, 0.1, 'sine'), 80)
      setTimeout(() => tone(784, 0.1, 'sine'), 160)
      setTimeout(() => tone(1046, 0.3, 'sine'), 240)
      setTimeout(() => tone(1568, 0.5, 'triangle', 0.16), 320)
    },
    pop() { tone(440, 0.06, 'sine', 0.12) },
    error() { tone(220, 0.2, 'sawtooth', 0.15) },
    listenStart() { tone(660, 0.1, 'sine', 0.08) },
    aiReplyStart() { tone(900, 0.08, 'triangle', 0.08) },
  }
}