<script setup>
import { useI18n } from 'vue-i18n'
import PageShell from '../components/PageShell.vue'
import AppButton from '../components/AppButton.vue'
import { useHeroesStore } from '../stores/heroes'
import banner from '../assets/prints/heroes-band.jpg'

// What Water Margin is about, for people who have never heard of it (Emily,
// 2026-12-26). Two rules for the copy: it names no hero (you may not have met
// them yet), and it doesn't give away the ending.
const { t, locale } = useI18n()
const heroes = useHeroesStore()

const WORDS = [
  ['jianghu', '江湖', 'jiānghú'],
  ['haohan', '好汉', 'hǎohàn'],
  ['jieyi', '结义', 'jiéyì'],
  ['titian', '替天行道', 'tì tiān xíng dào'],
  ['bishang', '逼上梁山', 'bī shàng Liángshān']
]
</script>

<template>
  <PageShell width="narrow" back>
    <article class="wm">
      <header class="wm__head">
        <img class="wm__banner" :src="banner" :alt="t('wmBannerAlt')" width="952" height="700">
        <h1 class="wm__title">{{ t('wmTitle') }}</h1>
        <p class="wm__name"><span class="brush" lang="zh-Hans">水浒传</span><span v-if="locale !== 'cn'" class="wm__pinyin">Shuǐhǔ Zhuàn</span></p>
        <p class="wm__lead">{{ t('wmIntro') }}</p>
      </header>

      <section class="wm__section wm__hall">
        <span class="hall" role="img" :aria-label="t('wmHallAlt')"><i class="hall__board" /><i class="hall__doors" /><i class="hall__lock" /></span>
        <div class="wm__text">
          <h2>{{ t('wmHallTitle') }}</h2>
          <p>{{ t('wmHall1') }}</p>
          <p>{{ t('wmHall2') }}</p>
          <p>{{ t('wmHall3') }}</p>
        </div>
      </section>

      <section class="wm__section wm__text">
        <h2>{{ t('wmMarshTitle') }}</h2>
        <p>{{ t('wmMarsh1') }}</p>
        <p>{{ t('wmMarsh2') }}</p>
      </section>

      <section class="wm__section wm__text">
        <h2>{{ t('wmHeroesTitle') }}</h2>
        <p>{{ t('wmHeroes1') }}</p>
        <div class="ranks" role="img" :aria-label="t('wmGridAlt')"><i v-for="n in 108" :key="n" :class="{ 'ranks__heavenly': n <= 36 }" /></div>
        <ul class="tiers">
          <li class="tiers__heavenly">{{ t('wmHeavenly') }}</li>
          <li>{{ t('wmEarthly') }}</li>
        </ul>
        <p>{{ t('wmHeroes2') }}</p>
      </section>

      <section class="wm__section wm__text">
        <h2>{{ t('wmNextTitle') }}</h2>
        <p>{{ t('wmNext') }}</p>
      </section>

      <section class="wm__section wm__text">
        <h2>{{ t('wmWordsTitle') }}</h2>
        <dl class="words">
          <div v-for="[key, cn, pinyin] in WORDS" :key="key" class="word">
            <dt><span class="brush word__cn" lang="zh-Hans">{{ cn }}</span><span v-if="locale !== 'cn'" class="wm__pinyin">{{ pinyin }}</span></dt>
            <dd>{{ t(`wmWord_${key}`) }}</dd>
          </div>
        </dl>
      </section>

      <section class="wm__section wm__text">
        <h2>{{ t('wmBookTitle') }}</h2>
        <p>{{ t('wmBook1') }}</p>
        <p>{{ t('wmBook2') }}</p>
      </section>

      <section v-if="heroes.enabled" class="wm__section wm__text">
        <h2>{{ t('wmJoinTitle') }}</h2>
        <p>{{ t('wmJoin') }}</p>
        <AppButton as="RouterLink" variant="solid" shape="sm" class="wm__go" :to="{ name: 'heroes' }">{{ t('heroesTitle') }}</AppButton>
      </section>
    </article>
  </PageShell>
</template>

<style scoped>
.wm { display: flex; flex-direction: column; gap: var(--s-12); }
.wm__head { display: flex; flex-direction: column; gap: var(--s-4); }
.wm__banner { display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: cover; object-position: 50% 12%; border: var(--bw-heavy) solid var(--c-ink); box-shadow: var(--shadow-hard); }
.wm__title { margin-top: var(--s-4); font-size: var(--t-2xl); line-height: var(--lh-tight); }
.wm__name { display: flex; align-items: baseline; gap: var(--s-3); margin: 0; font-size: var(--t-xl); line-height: 1.1; color: var(--c-seal); }
.wm__pinyin { font-size: var(--t-body-lg); color: var(--c-pinyin); }
.wm__lead { font-size: var(--t-lead); }
.wm__text { display: flex; flex-direction: column; gap: var(--s-4); }
.wm p, .wm dd { font-size: var(--t-lead); line-height: 1.6; }
.wm .wm__name { font-size: var(--t-xl); line-height: 1.1; }
.wm h2 { font-size: var(--t-lg); line-height: var(--lh-tight); }
.wm__go { align-self: flex-start; }

/* The hall's doors, from the same three pieces as the reveal (HeroCard.vue):
 * 64 x 88 art pixels at a whole-number scale. */
.hall { --k: 3px; position: relative; display: block; flex: none; width: calc(64 * var(--k)); height: calc(88 * var(--k)); background: #0F1222; }
.hall i { position: absolute; background-repeat: no-repeat; background-size: 100% 100%; image-rendering: pixelated; }
.hall__board { inset: 0 0 auto; height: calc(21 * var(--k)); background-image: url('../assets/sprites/hall-board.png'); }
.hall__doors { inset: calc(21 * var(--k)) 0 0; background-image: url('../assets/sprites/hall-doors.png'); }
.hall__lock { left: calc(21 * var(--k)); top: calc(64 * var(--k)); width: calc(22 * var(--k)); height: calc(11 * var(--k)); background-image: url('../assets/sprites/hall-lock.png'); }
.wm__hall { display: flex; flex-direction: column; align-items: center; gap: var(--s-6); }
@media (min-width: 720px) { .wm__hall { flex-direction: row; align-items: flex-start; gap: var(--s-8); } }

/* One square a hero, 18 across: two red rows, then four navy. */
.ranks { display: grid; grid-template-columns: repeat(18, minmax(0, 1fr)); gap: 3px; }
.ranks i { aspect-ratio: 1; background-color: #1B2140; border: 1px solid var(--c-ink); }
.ranks i.ranks__heavenly { background-color: var(--c-red-solid); border-color: var(--c-red-solid); }
.tiers { display: flex; flex-direction: column; gap: var(--s-2); margin: 0; padding: 0; list-style: none; font-size: var(--t-body-lg); color: var(--c-body); }
.tiers li { padding-left: var(--s-3); border-left: 6px solid #1B2140; outline: 0; }
.tiers .tiers__heavenly { border-color: var(--c-red-solid); }
:root[data-theme='dark'] .tiers li:not(.tiers__heavenly) { border-color: var(--c-ink); }

.words { display: flex; flex-direction: column; margin: 0; border-top: var(--bw-hair) solid var(--c-rule); }
.word { display: flex; flex-direction: column; gap: var(--s-1); padding: var(--s-4) 0; border-bottom: var(--bw-hair) solid var(--c-rule); }
.word dt { display: flex; flex-wrap: wrap; align-items: baseline; gap: var(--s-1) var(--s-3); }
.word__cn { font-size: var(--t-xl); line-height: 1.15; color: var(--c-ink); }
.word dd { margin: 0; color: var(--c-body); }
</style>
