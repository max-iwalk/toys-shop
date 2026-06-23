<template>
  <div class="filter-panel">
    <h4>筛选</h4>
    <div class="filter-section">
      <label>玩具类型</label>
      <div class="filter-options">
        <button
          :class="['opt', { active: modelValue === '' }]"
          @click="$emit('update:modelValue', ''); $emit('filter')"
        >全部</button>
        <button
          v-for="cat in categories" :key="cat"
          :class="['opt', { active: modelValue === cat }]"
          @click="$emit('update:modelValue', cat); $emit('filter')"
        >{{ cat }}</button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({ modelValue: String, categories: Array })
defineEmits(['update:modelValue', 'filter'])
</script>

<style scoped>
.filter-panel {
  background: #fff;
  border-radius: 10px;
  padding: 18px;
  box-shadow: 0 1px 6px rgba(0,0,0,0.06);
}
.filter-panel h4 {
  font-size: 15px;
  margin-bottom: 14px;
  color: #333;
}
.filter-section { margin-bottom: 14px; }
.filter-section label {
  display: block;
  font-size: 13px;
  color: #999;
  margin-bottom: 8px;
}
.filter-options {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.opt {
  padding: 6px 14px;
  border: 1px solid #eee;
  background: #f8f8f8;
  border-radius: 16px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
}
.opt:hover { border-color: #4a90d9; color: #4a90d9; }
.opt.active { background: #4a90d9; color: #fff; border-color: #4a90d9; }
</style>
