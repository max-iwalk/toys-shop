import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { childApi_ } from '../api/child'

export const useChildStore = defineStore('child', () => {
  const profile = ref(null)
  const today = ref({ habits: [], streaks: [], chests_available: [], total_stars: 0 })
  const badges = ref([])
  const streaks = ref([])
  const stats = ref(null)

  const totalStars = computed(() => profile.value?.total_stars ?? today.value?.total_stars ?? 0)
  const tiers = computed(() => profile.value?.tiers ?? [])
  const habits = computed(() => today.value.habits)
  const availableChests = computed(() => today.value.chests_available)
  const childName = computed(() => profile.value?.name ?? '小朋友')
  const childAvatar = computed(() => profile.value?.avatar ?? '🧸')
  const childGrade = computed(() => profile.value?.grade ?? 1)

  async function loadProfile() {
    profile.value = await childApi_.profile()
  }

  async function loadToday() {
    today.value = await childApi_.today()
  }

  async function loadBadges() {
    badges.value = await childApi_.badges()
  }

  async function loadStats() {
    stats.value = await childApi_.stats()
  }

  async function refreshAll() {
    await Promise.all([loadProfile(), loadToday(), loadBadges(), loadStats()])
  }

  async function doCheckin(habitId, note, autoApprove = true) {
    const res = await childApi_.checkin(habitId, note, autoApprove)
    await refreshAll()
    return res
  }

  async function doRedeem(toyId) {
    const res = await childApi_.redeem(toyId)
    await refreshAll()
    return res
  }

  async function openChest(chestId) {
    const res = await childApi_.openTreasure(chestId)
    await refreshAll()
    return res
  }

  return {
    profile, today, badges, streaks, stats,
    totalStars, tiers, habits, availableChests,
    childName, childAvatar, childGrade,
    loadProfile, loadToday, loadBadges, loadStats, refreshAll,
    doCheckin, doRedeem, openChest,
  }
})