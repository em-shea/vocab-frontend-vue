<script setup>
import { computed } from 'vue'

// A hero's idle loop on its own, at a whole-number scale so the pixels stay
// crisp. `silhouette` shows only the outline, for a hero not opened yet.
const props = defineProps({
  hero: { type: Object, required: true },
  scale: { type: Number, default: 2 },
  silhouette: { type: Boolean, default: false },
  // Standing still, for screens with many heroes at once.
  still: { type: Boolean, default: false }
})
const style = computed(() => ({
  '--k': props.scale,
  '--n': props.hero.frames,
  '--ms': `${props.hero.frameMs}ms`,
  '--bx': props.hero.bodyX,
  '--hr': props.hero.headroom,
  backgroundImage: `url("${props.hero.sprite}")`
}))
</script>

<template>
  <span class="hs" :class="{ 'hs--dark': silhouette, 'hs--still': still }" :style="style" aria-hidden="true" />
</template>

<style scoped>
.hs {
  display: block;
  flex: none;
  width: calc(64px * var(--k));
  height: calc((64px - var(--hr) * 1px) * var(--k));
  background-repeat: no-repeat;
  background-size: calc(var(--n) * 64px * var(--k)) calc(64px * var(--k));
  background-position: 0 100%;
  image-rendering: pixelated;
  transform: translateX(calc((32 - var(--bx)) * var(--k) * 1px));
  animation: hs-idle calc(var(--n) * var(--ms)) steps(var(--n)) infinite;
}
/* A cream edge so the dark shape stands clear of a busy print. */
.hs--dark { filter: brightness(0) drop-shadow(1.5px 0 0 #FAF5EA) drop-shadow(-1.5px 0 0 #FAF5EA) drop-shadow(0 -1.5px 0 #FAF5EA); }
.hs--still { animation: none; }
@keyframes hs-idle { to { background-position: calc(var(--n) * -64px * var(--k)) 100%; } }
@media (prefers-reduced-motion: reduce) { .hs { animation: none; } }
</style>
