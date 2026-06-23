import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { parentApi_ } from '../api/child'

const TOKEN_KEY = 'parent_token'

export const useParentStore = defineStore('parent', () => {
  const token = ref(localStorage.getItem(TOKEN_KEY) || '')
  const isAuthed = computed(() => !!token.value)
  const habits = ref([])
  const pending = ref([])
  const aiLogs = ref([])
  const stats = ref({ total: 0, by_grade: {}, by_category: {} })

  function setToken(t) {
    token.value = t
    localStorage.setItem(TOKEN_KEY, t)
  }
  function logout() {
    token.value = ''
    localStorage.removeItem(TOKEN_KEY)
  }

  async function login(username, password) {
    const res = await parentApi_.login(username, password)
    setToken(res.token)
    return res
  }

  function authHeaders() {
    return { headers: { 'X-Parent-Token': token.value } }
  }

  async function loadHabits() {
    habits.value = await parentApi_.habits()
  }
  async function createHabit(d) {
    const res = await parentApi_.createHabit(d)
    await loadHabits()
    return res
  }
  async function updateHabit(id, d) {
    await parentApi_.updateHabit(id, d)
    await loadHabits()
  }
  async function deleteHabit(id) {
    await parentApi_.deleteHabit(id)
    await loadHabits()
  }
  async function loadPending() {
    pending.value = await parentApi_.pending()
  }
  async function approve(cid, approve) {
    const res = await parentApi_.approve(cid, approve)
    await loadPending()
    return res
  }
  async function loadAiLogs() {
    aiLogs.value = await parentApi_.aiLogs()
  }
  async function grantTreasure(child_id) {
    return parentApi_.grantTreasure(child_id)
  }
  async function loadToyStats() {
    const { default: axios } = await import('axios')
    stats.value = (await axios.get('/api/stats')).data
  }

  return {
    token, isAuthed, habits, pending, aiLogs, stats,
    setToken, logout, login, authHeaders,
    loadHabits, createHabit, updateHabit, deleteHabit,
    loadPending, approve, loadAiLogs, grantTreasure,
    loadToyStats,
  }
})