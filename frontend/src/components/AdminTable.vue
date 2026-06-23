<template>
  <table class="admin-table">
    <thead>
      <tr>
        <th>图片</th>
        <th>名称</th>
        <th>年级</th>
        <th>价格</th>
        <th>类型</th>
        <th>操作</th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="toy in toys" :key="toy.id">
        <td>
          <img :src="toy.image" :alt="toy.name" class="table-img" />
        </td>
        <td>{{ toy.name }}</td>
        <td>{{ toy.grade }}年级</td>
        <td class="price">¥{{ toy.price }}</td>
        <td>{{ toy.category }}</td>
        <td class="actions">
          <router-link :to="`/admin/edit/${toy.id}`" class="btn-edit">编辑</router-link>
          <button class="btn-delete" @click="$emit('delete', toy.id)">删除</button>
        </td>
      </tr>
      <tr v-if="toys.length === 0">
        <td colspan="6" class="empty">暂无数据</td>
      </tr>
    </tbody>
  </table>
</template>

<script setup>
defineProps({ toys: Array })
defineEmits(['delete', 'refresh'])
</script>

<style scoped>
.admin-table {
  width: 100%;
  background: #fff;
  border-radius: 10px;
  overflow: hidden;
  box-shadow: 0 1px 6px rgba(0,0,0,0.06);
  border-collapse: collapse;
}
.admin-table th {
  background: #f8f9fa;
  padding: 14px 16px;
  text-align: left;
  font-size: 13px;
  color: #999;
  font-weight: 600;
}
.admin-table td {
  padding: 14px 16px;
  border-top: 1px solid #f0f0f0;
  font-size: 14px;
}
.table-img {
  width: 48px;
  height: 48px;
  object-fit: contain;
  background: #f8f9fa;
  border-radius: 4px;
}
.price { color: #e74c3c; font-weight: 600; }
.actions { display: flex; gap: 10px; }
.btn-edit {
  padding: 6px 14px;
  background: #4a90d9;
  color: #fff;
  border-radius: 4px;
  text-decoration: none;
  font-size: 13px;
}
.btn-edit:hover { opacity: 0.85; }
.btn-delete {
  padding: 6px 14px;
  background: #f0f0f0;
  color: #e74c3c;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
}
.btn-delete:hover { background: #fee; }
.empty { text-align: center; color: #999; padding: 40px !important; }
</style>
