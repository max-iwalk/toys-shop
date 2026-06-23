<template>
  <div class="not-found">
    <div class="big">404</div>
    <p>页面走丢啦</p>
    <button @click="$router.push('/')">回首页</button>
  </div>
</template>

<script setup>
</script>

<style scoped>
.not-found {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 60vh;
  gap: 12px;
}
.big { font-size: 96px; font-weight: 700; color: #4a90d9; }
p { font-size: 18px; color: #666; }
button {
  padding: 10px 24px;
  background: #4a90d9;
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 16px;
  cursor: pointer;
  transition: background 0.2s;
}
button:hover { background: #357abd; }
</style>