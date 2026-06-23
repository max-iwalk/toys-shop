<template>
  <div class="form-page">
    <h1>{{ isEdit ? '编辑玩具' : '新增玩具' }}</h1>
    <form class="toy-form card" @submit.prevent="handleSubmit">
      <div class="form-group">
        <label>玩具名称 *</label>
        <input v-model="form.name" class="input" type="text" required placeholder="请输入玩具名称" />
      </div>
      <div class="form-row">
        <div class="form-group">
          <label>适用年级 *</label>
          <select v-model.number="form.grade" class="input" required>
            <option value="">请选择</option>
            <option v-for="g in 6" :key="g" :value="g">{{ g }}年级</option>
          </select>
        </div>
        <div class="form-group">
          <label>市价 ¥</label>
          <input v-model.number="form.price" class="input" type="number" step="0.01" min="0" placeholder="0.00" />
        </div>
        <div class="form-group">
          <label>类型</label>
          <input v-model="form.category" class="input" list="cats" placeholder="益智/积木/电动/户外…"/>
          <datalist id="cats">
            <option v-for="cat in categories" :key="cat" :value="cat" />
          </datalist>
        </div>
      </div>

      <div class="form-row">
        <div class="form-group">
          <label>难度</label>
          <select v-model="form.difficulty" class="input">
            <option>简单</option><option>中等</option><option>困难</option>
          </select>
        </div>
        <div class="form-group">
          <label>积分价 ⭐</label>
          <input v-model.number="form.points_cost" class="input" type="number" min="1" placeholder="50" />
        </div>
        <div class="form-group">
          <label>解锁档位</label>
          <select v-model.number="form.unlock_tier" class="input">
            <option :value="1">等级 1（入门礼）</option>
            <option :value="2">等级 2（探索者）</option>
            <option :value="3">等级 3（小达人）</option>
            <option :value="4">等级 4（大师级）</option>
          </select>
        </div>
      </div>

      <div class="form-group checkbox-row">
        <label><input type="checkbox" v-model="form.is_limited" /> 限定玩具（家长才上架）</label>
      </div>

      <div class="form-group">
        <label>图片URL</label>
        <input v-model="form.image" class="input" type="text" placeholder="http/链接 或 /uploads/本地" />
        <img v-if="form.image" :src="form.image" class="image-preview" loading="lazy" @error="$event.target.style.display='none'" />
      </div>
      <div class="form-group">
        <label>详细描述</label>
        <textarea v-model="form.description" class="input" rows="4" placeholder="请输入玩具描述"></textarea>
      </div>
      <div class="form-actions">
        <button type="submit" class="btn" :disabled="submitting">
          {{ submitting ? '保存中…' : '保存' }}
        </button>
        <router-link to="/admin" class="btn ghost">取消</router-link>
      </div>
    </form>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { fetchToy, createToy, updateToy, fetchCategories } from '../api/toy'
import { useToast } from '../composables/useToast'

const route = useRoute()
const router = useRouter()
const isEdit = computed(() => !!route.params.id)
const submitting = ref(false)
const toast = useToast()
const categories = ref([])

const form = ref({
  name: '',
  grade: '',
  price: null,
  category: '',
  image: '',
  description: '',
  difficulty: '中等',
  points_cost: 50,
  unlock_tier: 1,
  is_limited: 0,
})

onMounted(async () => {
  categories.value = (await fetchCategories()).data
  if (isEdit.value) {
    const { data } = await fetchToy(route.params.id)
    Object.assign(form.value, data, {
      is_limited: data.is_limited ? 1 : 0,
    })
  }
})

async function handleSubmit() {
  submitting.value = true
  try {
    if (isEdit.value) await updateToy(route.params.id, form.value)
    else await createToy(form.value)
    toast.success('保存成功')
    router.push('/admin')
  } catch (e) {
    toast.error('保存失败：' + (e.response?.data?.error || e.message))
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.form-page { max-width: 760px; margin: 0 auto; padding: var(--gap); }
h1 { margin-bottom: 24px; font-size: var(--fs-xl); }
.toy-form { padding: clamp(24px, 4vw, 40px); }
.form-group { margin-bottom: 18px; }
.form-group label { display: block; margin-bottom: 6px; font-weight: 600; color: var(--c-text-soft); }
.input {
  width: 100%; padding: 12px 16px; border: 2px solid var(--c-border);
  border-radius: 10px; font-size: var(--fs-base); font-family: inherit;
  transition: border-color var(--t-fast);
}
.input:focus { outline: none; border-color: var(--c-primary); }
textarea.input { resize: vertical; }
.form-row { display: flex; gap: 16px; flex-wrap: wrap; }
.form-row .form-group { flex: 1; min-width: 140px; }
.checkbox-row label { display: inline-flex; align-items: center; gap: 8px; font-size: var(--fs-base); }
.image-preview {
  margin-top: 10px; max-width: 200px; max-height: 200px;
  border-radius: 10px; object-fit: contain; background: #f8f9fa;
}
.form-actions { display: flex; gap: 12px; margin-top: 24px; }
</style>