<script setup>
import { useI18n } from 'vue-i18n'
import SectionHead from '../SectionHead.vue'
import HeroParade from '../heroes/HeroParade.vue'
import print from '../../assets/prints/heroes-board.jpg'

// Who the heroes are and how they arrive, with the finished ones showing their
// moves in outline. New people hear about heroes here; in the app they are just
// part of it (Emily, 2027-01-02). The band at the foot tells the novel's story.
const { t } = useI18n()
</script>

<template>
  <section class="split">
    <div class="split__text">
      <SectionHead :title="t('collectHeadline')" />
      <p>{{ t('collectBody') }}</p>
    </div>
    <div class="stage">
      <!-- One corner of a print, faint under a navy wash. -->
      <img class="stage__print" :src="print" alt="" aria-hidden="true">
      <HeroParade />
    </div>
  </section>
</template>

<style scoped>
.split { display: grid; gap: var(--s-6); align-items: center; }
.split__text { display: flex; flex-direction: column; gap: var(--s-4); min-width: 0; }
.stage {
  position: relative;
  isolation: isolate;
  overflow: hidden;
  padding-top: var(--s-6);
  background-color: #1B2140;
  border: var(--bw-heavy) solid var(--c-ink);
  box-shadow: var(--shadow-hard);
}
.stage::before { content: ''; position: absolute; inset: 0; z-index: -1; background: rgb(27 33 64 / 0.84); }
.stage__print { position: absolute; inset: 0; z-index: -2; width: 100%; height: 100%; object-fit: cover; object-position: 30% 0; transform: scale(2.1); transform-origin: 62% 12%; }

@media (min-width: 720px) {
  .split { grid-template-columns: minmax(0, 0.8fr) minmax(0, 1fr); gap: var(--s-8); }
  .stage { order: -1; }
}
</style>
