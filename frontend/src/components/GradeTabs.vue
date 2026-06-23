<template>
  <div class="grade-tabs">
    <button
      :class="['tab', { active: modelValue === null }]"
      @click="$emit('update:modelValue', null); $emit('change')"
    >全部年级</button>
    <button
      v-for="g in 6" :key="g"
      :class="['tab', { active: modelValue === g }]"
      @click="$emit('update:modelValue', g); $emit('change')"
    >{{ g }}年级</button>
  </div>
</template>

<script setup>
defineProps({ modelValue: [Number, null] })
defineEmits(['update:modelValue', 'change'])
</script>

<style scoped>
.grade-tabs {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.tab {
  padding: 8px 18px;
  border: 1px solid #ddd;
  background: #fff;
  border-radius: 20px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}
.tab:hover { border-color: #4a90d9; color: #4a90d9; }
.tab.active {
  background: #4a90d9;
  color: #fff;
  border-color: #4a90d9;
}
</style>
