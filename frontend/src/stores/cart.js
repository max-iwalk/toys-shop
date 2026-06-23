import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useCartStore = defineStore('cart', () => {
  const items = ref(JSON.parse(localStorage.getItem('cart') || '[]'))

  const totalCount = computed(() => items.value.reduce((sum, item) => sum + item.quantity, 0))
  const totalPrice = computed(() => items.value.reduce((sum, item) => sum + item.price * item.quantity, 0))

  function saveToStorage() {
    localStorage.setItem('cart', JSON.stringify(items.value))
  }

  function addToCart(toy) {
    const existing = items.value.find(item => item.id === toy.id)
    if (existing) {
      existing.quantity++
    } else {
      items.value.push({ ...toy, quantity: 1 })
    }
    saveToStorage()
  }

  function removeFromCart(toyId) {
    items.value = items.value.filter(item => item.id !== toyId)
    saveToStorage()
  }

  function updateQuantity(toyId, quantity) {
    const item = items.value.find(item => item.id === toyId)
    if (item) {
      if (quantity <= 0) {
        removeFromCart(toyId)
      } else {
        item.quantity = quantity
        saveToStorage()
      }
    }
  }

  function clearCart() {
    items.value = []
    saveToStorage()
  }

  return { items, totalCount, totalPrice, addToCart, removeFromCart, updateQuantity, clearCart }
})
