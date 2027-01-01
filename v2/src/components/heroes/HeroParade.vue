<script setup>
import { computed, ref } from 'vue'
import { heroById, heroIds } from '../../lib/heroes'

// Every finished hero takes a turn: fades in, makes their battle move, fades away,
// over and over until the pop-up is closed (Emily, 2027-01-01). Outlines only, so
// nobody is given away. With reduced motion the first one just stands there.
defineProps({
  scale: { type: Number, default: 4 } // whole numbers keep the pixels crisp
})

const FADE = 350
const REST = 150 // standing still before and after the move
// These five first, as their moves differ most; then the rest. New heroes join by
// themselves once they have a battle strip.
const LEAD = ['lin-chong', 'lu-zhishen', 'hu-sanniang', 'wu-song', 'li-kui']
const cast = [...new Set([...LEAD, ...heroIds])].map(heroById).filter((h) => h?.battle)

const turn = ref(0)
const hero = computed(() => cast[turn.value % cast.length])
const style = computed(() => {
  const move = hero.value.battleFrames * hero.value.battleMs
  return {
    '--n': hero.value.battleFrames,
    '--bx': hero.value.bodyX,
    '--strip': `url("${hero.value.battle}")`,
    '--fade': `${FADE}ms`,
    '--move': `${move}ms`,
    '--move-at': `${FADE + REST}ms`,
    '--out': `${FADE + 2 * REST + move}ms`
  }
})
// The next one's picture is fetched while this one is on, so nobody steps in late.
function fetchNext () { new Image().src = cast[(turn.value + 1) % cast.length].battle }
fetchNext()
function next (e) {
  if (!e.animationName.startsWith('leave')) return
  turn.value++
  fetchNext()
}
</script>

<template>
  <div class="parade" :style="{ '--k': scale }" aria-hidden="true">
    <i :key="turn" class="parade__hero" :data-hero="hero.id" :style="style" @animationend="next" />
  </div>
</template>

<style scoped>
.parade { position: relative; height: calc(64px * var(--k)); overflow: hidden; }
/* The sprite's shape cut out of one flat color. */
.parade__hero {
  position: absolute; left: 50%; bottom: 0;
  width: calc(64px * var(--k)); height: calc(64px * var(--k));
  margin-left: calc(var(--bx) * var(--k) * -1px);
  background: #F6EFDC;
  mask: var(--strip) 0 0 / calc(var(--n) * 64px * var(--k)) 100% repeat-x;
  image-rendering: pixelated;
  animation: appear var(--fade) ease-out both, move var(--move) steps(var(--n)) var(--move-at), leave var(--fade) ease-in var(--out) forwards;
}
@keyframes appear { from { opacity: 0; } to { opacity: 1; } }
@keyframes leave { from { opacity: 1; } to { opacity: 0; } }
@keyframes move { to { mask-position: calc(var(--n) * -64px * var(--k)) 0; } }
@media (prefers-reduced-motion: reduce) { .parade__hero { animation: none; } }
</style>
