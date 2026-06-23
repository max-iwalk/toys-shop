<template>
  <div class="detail-page" v-if="loaded">
    <div v-if="toy" class="detail-card">
      <div class="toy-image">
        <img :src="toy.image" :alt="toy.name" loading="lazy" @error="onImgErr" referrerpolicy="no-referrer" />
      </div>
      <div class="toy-info">
        <h1>{{ toy.name }}</h1>
        <div class="tags">
          <span class="pill">{{ toy.grade }}年级</span>
          <span class="pill">{{ toy.category }}</span>
          <span v-if="toy.difficulty" class="pill">{{ toy.difficulty }}</span>
          <span v-if="toy.is_limited" class="pill" style="background:#fff3e0;color:#9c5a00">✨限定</span>
        </div>
        <div class="price-block">
          <span class="price">⭐ {{ toy.points_cost }}</span>
          <span class="unit">积分价</span>
          <span v-if="toy.price" class="usd">（市价 ¥{{ toy.price }}）</span>
        </div>
        <p class="desc">{{ toy.description }}</p>
        <div class="unlock-line" v-if="locked">
          🔒 需达 <strong>{{ tierRequired.stars_required }} 星</strong>解锁 · 你还差 {{ deficit }} 颗
        </div>
        <div class="actions">
          <button class="btn" :disabled="cantRedeem" @click="handleRedeem">
            {{ cantRedeem ? (locked ? '未解锁' : '星星不够') : '🛒 兑换它！' }}
          </button>
          <button class="btn ghost" @click="$router.back()">◀ 返回</button>
        </div>
      </div>
    </div>
    <div v-else class="missing">
      <p>玩具走丢了…</p>
      <button class="btn ghost" @click="$router.push('/toys')">回玩具库</button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { childApi_ } from '../api/child'
import { useChildStore } from '../stores/child'
import { useUiStore } from '../stores/ui'
import { useToast } from '../composables/useToast'
import { useSound } from '../composables/useSound'

const route = useRoute()
const child = useChildStore()
const ui = useUiStore()
const toast = useToast()
const sound = useSound()
const loaded = ref(false)
const toy = ref(null)
const tiers = ref([])

const locked = computed(() => {
  const t = tiers.value.find(t => t.tier === toy.value?.unlock_tier)
  return t && !t.unlocked
})
const tierRequired = computed(() => tiers.value.find(t => t.tier === toy.value?.unlock_tier) || {})
const deficit = computed(() => tierRequired.value.stars_required - child.totalStars)
const cantRedeem = computed(() => locked.value || child.totalStars < (toy.value?.points_cost || 0))

onMounted(async () => {
  await child.loadProfile()
  const toys = await childApi_.toys()
  tiers.value = toys.tiers
  toy.value = await childApi_.toyDetail(route.params.id)
  loaded.value = true
})

async function handleRedeem() {
  const ok = await ui.confirm({
    title: '确认兑换',
    message: `用 ${toy.value.points_cost} 星星兑换"${toy.value.name}"吗？找爸爸/妈妈去领奖～`,
    confirmText: '🎁 确认兑换',
  })
  if (!ok) return
  try {
    const res = await child.doRedeem(toy.value.id)
    sound.redeem()
    ui.triggerStarPop()
    // 派发开箱弹窗
    document.dispatchEvent(new CustomEvent('celebrate:redeem', { detail: { toy_name: res.toy_name } }))
  } catch (e) {
    toast.error(e.response?.data?.error || '兑换失败')
    sound.error()
  }
}

function onImgErr(e) {
  e.target.style.display = 'none'
}
</script>

<style scoped>
.detail-page { max-width: 1000px; margin: 0 auto; padding: var(--gap); }
.detail-card {
  display: flex; gap: 40px;
  background: var(--c-card); border-radius: var(--radius);
  padding: clamp(24px, 4vw, 48px); box-shadow: var(--shadow-lg);
}
.toy-image {
  width: clamp(220px, 32vw, 420px); height: clamp(220px, 32vw, 420px);
  background: #f8f9fa; border-radius: 14px;
  display: flex; align-items: center; justify-content: center; overflow: hidden;
  flex-shrink: 0;
}
.toy-info { flex: 1; display: flex; flex-direction: column; gap: 16px; }
.toy-info h1 { font-size: var(--fs-2xl); color: var(--c-text); }
.tags { display: flex; flex-wrap: wrap; gap: 8px; }
.price-block { display: flex; align-items: baseline; gap: 8px; }
.price { font-size: var(--fs-hero); color: var(--c-star); font-weight: 800; text-shadow: 0 0 12px var(--c-star-glow); }
.unit { font-size: var(--fs-lg); color: var(--c-text-soft); }
.usd { font-size: 0.85em; color: var(--c-text-soft); }
.desc { color: var(--c-text-soft); line-height: 1.7; font-size: var(--fs-base); }
.unlock-line { padding: 12px 18px; background: #fff3e0; border-radius: 12px; color: #9c5a00; font-weight: 600; }
.actions { display: flex; gap: 16px; margin-top: auto; }
.missing { text-align: center; padding: 80px; color: var(--c-text-soft); }
.missing button { margin-top: 16px; }
</style>