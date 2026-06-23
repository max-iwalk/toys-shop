<template>
  <div id="app-root">
    <router-view />
    <ToastHost />
    <ModalHost />
    <StarBurst />
    <ConfettiRain />
    <CelebrationOverlay />
    <VoiceIndicator />
    <SubtitleBar />
  </div>
</template>

<script setup>
import { onMounted, onUnmounted } from 'vue'
import ToastHost from './components/ToastHost.vue'
import ModalHost from './components/ModalHost.vue'
import StarBurst from './components/StarBurst.vue'
import ConfettiRain from './components/ConfettiRain.vue'
import CelebrationOverlay from './components/CelebrationOverlay.vue'
import VoiceIndicator from './components/VoiceIndicator.vue'
import SubtitleBar from './components/SubtitleBar.vue'
import { useSSE } from './composables/useSSE'

const sse = useSSE()
onMounted(() => sse.start())
onUnmounted(() => sse.stop())
</script>