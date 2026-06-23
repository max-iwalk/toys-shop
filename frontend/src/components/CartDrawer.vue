<template>
  <transition name="slide">
    <div v-if="visible" class="cart-overlay" @click.self="$emit('update:visible', false)">
      <div class="cart-drawer">
        <div class="drawer-header">
          <h3>购物车</h3>
          <button class="close-btn" @click="$emit('update:visible', false)">&times;</button>
        </div>
        <div class="drawer-body">
          <div v-if="cartStore.items.length === 0" class="empty-cart">购物车是空的</div>
          <div v-for="item in cartStore.items" :key="item.id" class="cart-item">
            <img :src="item.image" :alt="item.name" class="item-img" />
            <div class="item-info">
              <div class="item-name">{{ item.name }}</div>
              <div class="item-price">¥{{ item.price }}</div>
              <div class="item-qty">
                <button @click="cartStore.updateQuantity(item.id, item.quantity - 1)">-</button>
                <span>{{ item.quantity }}</span>
                <button @click="cartStore.updateQuantity(item.id, item.quantity + 1)">+</button>
                <button class="remove-btn" @click="cartStore.removeFromCart(item.id)">删除</button>
              </div>
            </div>
          </div>
        </div>
        <div class="drawer-footer" v-if="cartStore.items.length > 0">
          <div class="total">
            合计: <span class="total-price">¥{{ cartStore.totalPrice.toFixed(2) }}</span>
          </div>
          <button class="clear-btn" @click="cartStore.clearCart()">清空购物车</button>
        </div>
      </div>
    </div>
  </transition>
</template>

<script setup>
import { useCartStore } from '../stores/cart'
const cartStore = useCartStore()
defineProps({ visible: Boolean })
defineEmits(['update:visible'])
</script>

<style scoped>
.cart-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0,0,0,0.3);
  z-index: 200;
  display: flex;
  justify-content: flex-end;
}
.cart-drawer {
  width: 380px;
  height: 100%;
  background: #fff;
  display: flex;
  flex-direction: column;
  box-shadow: -4px 0 20px rgba(0,0,0,0.1);
}
.slide-enter-active, .slide-leave-active { transition: all 0.3s; }
.slide-enter-from .cart-drawer, .slide-leave-to .cart-drawer { transform: translateX(100%); }

.drawer-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px 20px;
  border-bottom: 1px solid #eee;
}
.drawer-header h3 { font-size: 18px; }
.close-btn {
  background: none;
  border: none;
  font-size: 24px;
  cursor: pointer;
  color: #999;
}
.drawer-body {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px;
}
.empty-cart { text-align: center; color: #999; padding: 40px; }
.cart-item {
  display: flex;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
}
.item-img {
  width: 64px;
  height: 64px;
  object-fit: contain;
  background: #f8f9fa;
  border-radius: 6px;
}
.item-info { flex: 1; }
.item-name { font-size: 14px; font-weight: 500; margin-bottom: 4px; }
.item-price { font-size: 15px; color: #e74c3c; font-weight: 600; margin-bottom: 6px; }
.item-qty {
  display: flex;
  align-items: center;
  gap: 8px;
}
.item-qty button {
  width: 28px;
  height: 28px;
  border: 1px solid #ddd;
  background: #fff;
  border-radius: 4px;
  cursor: pointer;
  font-size: 16px;
}
.item-qty button:hover { border-color: #4a90d9; }
.remove-btn {
  margin-left: auto;
  color: #e74c3c;
  font-size: 13px;
  border: none;
  background: none;
  cursor: pointer;
}
.drawer-footer {
  padding: 16px 20px;
  border-top: 1px solid #eee;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.total { font-size: 16px; }
.total-price { color: #e74c3c; font-weight: 700; font-size: 20px; }
.clear-btn {
  padding: 8px 16px;
  background: #f0f0f0;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  color: #666;
}
</style>
