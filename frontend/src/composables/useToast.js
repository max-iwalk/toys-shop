import { useUiStore } from '../stores/ui'

export function useToast() {
  const ui = useUiStore()
  return {
    success: (m) => ui.toast(m, 'success'),
    info: (m) => ui.toast(m, 'info'),
    warn: (m) => ui.toast(m, 'warn'),
    error: (m) => ui.toast(m, 'error'),
    star: (m) => ui.toast(m, 'star'),
  }
}