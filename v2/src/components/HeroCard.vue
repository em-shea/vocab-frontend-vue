<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, provide, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import HeroLine from './HeroLine.vue'

// The collectible hero card. One component, three layouts:
//
//   framed    a bordered card: header strip, framed art window, a small facts
//             panel (star and weapon) and a footer (trading-card portrait,
//             63:88, up to 320px wide; sprite at 4x)
//   full-art  the print fills the card; text sits on solid plates laid over it
//             (63:88, up to 320px wide; sprite at 5x, 320px frames)
//   compact   a landscape card for lists and phones (about 420 x 180; sprite 2x)
//
// The card shows no stats, power numbers or abilities: the game rules are not
// defined, and nothing here may imply that one hero is stronger than another.
// The rank is where a hero stands in the novel's own list of 108.
//
// `hero` fields: rank, tier ('天罡' | '地煞'), name, pinyin, nameEn, nickname,
// nicknameEn, and three facts, each { cn, en, pinyin }: `star` (星宿), `weapon`
// (兵器) and `background` (出身, labelled "Background" in English: an occupation or a family position). `pinyin` is
// syllables with tone marks, ONE PER CHINESE CHARACTER (punctuation takes none),
// with " / " between words ("bīng shū / shēn tōng"); each word's pinyin is shown in a
// pop-up over that word (see HeroLine). A string without " / " is one word per syllable.
// If the counts do not match, the line is shown without pinyin and a warning is logged in dev.
// `nicknamePinyin` is the nickname's pinyin as written ("huā héshang"). In
// guided mode the nickname and the name are each underlined as one word and
// pop up their pinyin below (`nicknamePinyin`, and `pinyin` for the name).
// Also an optional quote ({ cn, en, pinyin, sourceCn, sourceEn }), an optional
// story ({ en, cn }) and printCredit ({ en, cn }) for the back of the card (the credit is shown in the print viewer, not on the back face), and
// the image imports print, sprite (a strip of `frames` 64px frames, so 64*frames
// wide and 64 high; `frames` defaults to 4) and silhouette (one 64px frame).
//
// Three optional sprite-placement fields, because the art is rarely centred in
// its 64x64 frame: `bodyX`, the column (0 to 63) the body is centred on, not
// counting a weapon that sticks out to one side (default 32, the middle);
// `headroom`, the number of empty rows at the top of the frame (default 0); and
// `feetRow`, the frame row (0 to 63) the feet stand on (default 63, the bottom
// row). The sprite is shifted by (32 - bodyX) whole sprite pixels so the body
// sits on the card's centre line, and pulled up by `headroom` rows so the empty
// rows cost no card height (they pass behind the name plate). A flat drop
// shadow (24 x 4 frame pixels, translucent navy) is drawn under the feet, on
// the centre line, with its centre at `feetRow`. Locked cards have none.
//
// `printY` (0 to 100, default 30) is how far down the print the back of the card
// is cropped, for prints whose head sits at the very top (Wu Yong).
//
// Name line, every layout: the nickname (绰号, the epithet) and the name read as
// ONE title in the novel's own word order, 大刀关胜: same size, same ink colour,
// same brush font, a small gap between, on ONE line that never wraps. One shared
// size per layout (--name-size) is chosen so the worst case, a four-character
// nickname with a three-character name, fits next to the rank.
//
// `printOpacity` (default 0.4) and `printBrightness` (default 1) set how strong
// and how dark the print is behind the hero, for a light figure that gets lost
// against a pale print (Yan Qing). The back always shows the print as it is.
//
// `reading` ('guided' by default, or 'immersive') is how much help the card
// gives. It is independent of the interface locale (`lang`).
//   guided     pinyin and English. Pinyin is on demand: each Chinese WORD is a
//              button (see HeroLine) that pops its pinyin up in a small bubble on
//              hover or click, so nothing in the card ever moves. The subline under the name is the nickname
//              in curly quotes, then the pinyin, in BOTH locales: “Great Blade”
//              Guān Shèng. Fact values and the quote are Chinese; the pinyin pops up in a bubble above
//              (the English stays on its own line beneath). The
//              fact labels, the story, the credit and the quote's source follow
//              the interface locale.
//   immersive  Chinese only: no pinyin, no English, nothing Latin on the card
//              (the rank numbers apart). No subline; the fact labels (星宿, 兵器,
//              出身), story, source, credit and locked-card text are Chinese
//              whatever the locale. The flip button stays in the locale: it is
//              interface, not card content.
//
// Front faces carry three facts, in this order: weapon, background, and star
// (last, as the least interesting; Emily, 2026-12-27). Framed and full art show
// them as a three-row list, compact as its meta line. There is no quote on the front. The back is the print band, the name line, the story,
// the quote (Chinese, English when guided, source). A small expand button in the
// corner of the print band opens the whole print in a native modal dialog, with
// its credit beneath (UI locale when guided, Chinese when immersive).
//
// Same text box in every state: on full art and framed fronts the art area has a
// FIXED height (--art-h; full art also fixes the name plate, --name-h, and framed
// its header, --head-h) and the fact plate or panel takes the rest of the card, so
// the plate is the same height whether the card is guided, immersive or locked,
// and the sprite never moves between modes. The plate is compact so the sprite
// gets the room: each fact is ONE row (label, the Chinese, then the English in
// muted small type on the same line, wrapping beneath only when it must). The art
// heights are sized so the guided facts of the longest lab heroes (Guan Sheng's
// weapon and Hu Sanniang's background wrap their English) fit at 320px.
//
// `state`: 'revealed' shows everything; 'locked' swaps the sprite for the
// silhouette, fades the print, and leaves out the name, nickname, the facts, the
// quote and the sprite's shadow. The rank and tier stay: they say where the
// empty slot is.
//
// `face`: 'front' (default) or 'back'. The back shows the print at full
// strength, then a solid plate with the name line, the story and the quote. A locked card has no back: `face` and `flippable` are ignored.
//
// `reveal` (full art only): plays the new-hero reveal once on mount. The card
// lies face down until it is tapped (or, with `autoTurn`, for a moment); then it turns over twice and lands with
// the print, two empty text boxes and no hero. The hero shimmers into view and
// holds still for a moment, then the card jolts and they play their battle move
// once (`battle`, a strip of `battleFrames` 64px frames at `battleMs` a frame,
// ending on the idle's first frame) and settle into the idle. Then the words
// fade in: the rank and name, then each fact. Tapping an
// idling hero with a battle strip plays the move again (any card, not only
// the reveal). Without
// a battle strip the hero goes straight to the idle. Under prefers-reduced-motion
// everything is shown at once. Remount the card (a new `key`) to replay it.
// `frameMs` is the idle's time per frame (default 160).
//
// `entrance` (full art only): on mount the hero holds still for a moment, then
// plays the battle move once and settles into the idle, as at the end of the
// reveal (Emily, 2026-12-31). Not under prefers-reduced-motion.
//
// `flippable`: renders both faces and a real button that turns the card over
// (3D rotateY, or a plain swap under prefers-reduced-motion). The hidden face
// is `inert` and `aria-hidden`, so it is neither focusable nor read out. A hero
// with no story has no back and is not flippable.
//
// The two tiers are told apart by colour and by shape as well as by text. The
// rank seal follows 天圆地方, "heaven is round, earth is square" (the old
// picture of the cosmos): a ROUND vermilion seal for the 36 Heavenly Spirits
// (天罡), a SQUARE navy seal for the 72 Earthly Fiends (地煞), the rank number
// centred on top. Circles are otherwise not used; this is the one exception to
// the square-corners rule. Full art drops the seal for a plain rank number in
// the frame's color, the same for both tiers for now (Emily, 2026-12-29).
const props = defineProps({
  hero: { type: Object, required: true },
  variant: { type: String, default: 'framed', validator: (v) => ['framed', 'full-art', 'compact'].includes(v) },
  state: { type: String, default: 'revealed', validator: (v) => ['revealed', 'locked'].includes(v) },
  face: { type: String, default: 'front', validator: (v) => ['front', 'back'].includes(v) },
  flippable: { type: Boolean, default: false },
  // Play the new-hero reveal on mount (full art only).
  reveal: { type: Boolean, default: false },
  // Turn over by itself after a moment, for someone who already tapped Reveal.
  autoTurn: { type: Boolean, default: false },
  // Play the battle move once on mount (full art only).
  entrance: { type: Boolean, default: false },
  // How much help the card gives: pinyin and English, or Chinese only. Independent of the locale.
  reading: { type: String, default: 'guided', validator: (v) => ['guided', 'immersive'].includes(v) }
})

// `revealed`: the reveal has finished playing (at once under reduced motion).
const emit = defineEmits(['revealed'])

const { t, locale } = useI18n()

const locked = computed(() => props.state === 'locked')
const immersive = computed(() => props.reading === 'immersive')
// Chinese is the language of the card's own text in immersive mode and in the cn locale.
const zh = computed(() => immersive.value || locale.value === 'cn')
// Card copy: Chinese whatever the locale when immersive; the flip button uses t() directly.
const msg = (key, named = {}) => (immersive.value ? t(key, named, { locale: 'cn' }) : t(key, named))
const heavenly = computed(() => props.hero.tier === '天罡')
const tierGloss = computed(() => msg(heavenly.value ? 'heroCardTierHeavenly' : 'heroCardTierEarthly'))
const rankText = computed(() => msg('heroCardRank', { n: props.hero.rank }))
// Full art has no visible footer, so its screen-reader text carries the tier too.
const rankTierText = computed(() => msg('heroCardRankTier', { n: props.hero.rank, tier: tierGloss.value }))
const lockedText = computed(() => msg('heroCardLocked'))
const quote = computed(() => props.hero.quote || null)
const quoteSource = computed(() => (quote.value ? (zh.value ? quote.value.sourceCn : quote.value.sourceEn) : ''))
// Second line under the name (guided only): the nickname in curly quotes, then the pinyin,
// matching the Chinese order (“Great Blade” Guān Shèng), in both locales.
const subline = computed(() => `\u201C${props.hero.nicknameEn}\u201D ${props.hero.pinyin}`)
const showSub = computed(() => !locked.value && !immersive.value)
const artLabel = computed(() =>
  locked.value
    ? msg('heroCardArtLocked')
    : msg('heroCardArt', { name: zh.value ? props.hero.name : props.hero.nameEn }))

// The three facts, in front-face order.
const facts = computed(() => [
  ['weapon', 'heroCardWeapon', props.hero.weapon],
  ['background', 'heroCardBackground', props.hero.background],
  ['star', 'heroCardStar', props.hero.star]
].filter(([, , f]) => f).map(([key, label, f]) => ({ key, label: msg(label), cn: f.cn, pinyin: f.pinyin, en: immersive.value ? '' : f.en })))

const story = computed(() => (props.hero.story ? (zh.value ? props.hero.story.cn : props.hero.story.en) : ''))
// Shown in the print viewer, not on the back face itself.
const printCredit = computed(() => (props.hero.printCredit ? (zh.value ? props.hero.printCredit.cn : props.hero.printCredit.en) : ''))

// Flipping. Locked cards and heroes without a story have no back.
const hasBack = computed(() => !locked.value && Boolean(story.value))
const canFlip = computed(() => props.flippable && hasBack.value)
const showBack = ref(props.face === 'back')
watch(() => props.face, (f) => { showBack.value = f === 'back' })
const backUp = computed(() => hasBack.value && showBack.value)
// Static back: only the back is rendered. Flippable: both, one hidden.
const renderFront = computed(() => canFlip.value || !backUp.value)
const renderBack = computed(() => canFlip.value || backUp.value)
// Face down before the reveal, the front isn't read out either: the hero is a surprise.
const frontHidden = computed(() => (canFlip.value && backUp.value) || faceDown.value)
const backHidden = computed(() => canFlip.value && !backUp.value)
const flip = () => { showBack.value = !showBack.value }
// Full art flips with a turn icon on each face (see the template); the hidden
// face is inert, so after a flip focus follows to the icon on the new side.
const flipFront = ref(null)
const flipBack = ref(null)
const flipFromIcon = () => {
  const hadFocus = document.activeElement?.classList.contains('flipicon')
  flip()
  if (hadFocus) nextTick(() => (backUp.value ? flipBack : flipFront).value?.focus())
}

// Pinyin bubbles: one pinned per card. Escape, a click outside and flipping close it.
const openId = ref(null)
const root = ref(null)
provide('heroPinyin', { openId })
watch(showBack, () => { openId.value = null })
const onKey = (e) => { if (e.key === 'Escape') openId.value = null }
const onPointer = (e) => { if (openId.value && !(e.target instanceof Element && root.value?.contains(e.target) && e.target.closest('.hl__btn'))) openId.value = null }
onMounted(() => { document.addEventListener('keydown', onKey); document.addEventListener('pointerdown', onPointer) })
onBeforeUnmount(() => { document.removeEventListener('keydown', onKey); document.removeEventListener('pointerdown', onPointer) })
// The print viewer: a native modal dialog on the back face.
const viewer = ref(null)
const expandBtn = ref(null)
const openViewer = () => { if (viewer.value && !viewer.value.open) viewer.value.showModal() }
const closeViewer = () => { viewer.value?.close() }
const onViewerClick = (e) => { if (e.target === viewer.value) closeViewer() }
const sideText = computed(() => t(backUp.value ? 'heroCardShowingBack' : 'heroCardShowingFront'))

// Whole-number sprite scale, so the pixel art stays crisp: 5x (320px frames) in
// full art, 4x framed, 2x compact. A full-art hero needs the empty headroom rows
// to pull the drawn part up into the 14rem figure (Guan Sheng: 43 drawn rows).
const scale = computed(() => (props.variant === 'compact' ? 2 : props.variant === 'full-art' ? 5 : 4))

// The new-hero reveal: 'ready' (the card lies face down, showing the shared
// card back; tapping it is the reveal), 'turn' (it lifts and turns over twice:
// the back shows again on the first pass, so the hero isn't given away),
// 'land' (face up, a gleam crossing it: the print, two empty text boxes and no
// hero yet), 'shimmer' (the hero's outline glows white, then color floods in),
// 'pose' (a still moment to look at the hero), 'battle' (the move, once), then
// 'idle' while the words fade in: the rank with the whole name, then each fact
// with its label. When the last has settled the reveal is done: the flip
// button appears and the card behaves as a normal one. Each value's start
// time, from when the words begin, goes to the CSS as --at.
const REVEAL_FIRST = 300
const REVEAL_STEP = 400
const REVEAL_FADE = 550 // matches the CSS
const TURN_MS = 1500 // the card lifts, turns over and lands; matches the CSS
const LAND_MS = 750 // a still moment on the landed card before the hero arrives; longer than the CSS gleam
const AUTO_TURN_MS = 600 // with autoTurn, long enough to see the card lying face down
const SHIMMER_MS = 1600 // matches the CSS
const POSE_MS = 500
const revealAt = (i) => REVEAL_FIRST + i * REVEAL_STEP
const revealDone = ref(false)
const revealing = computed(() => props.reveal && props.variant === 'full-art' && !locked.value && !backUp.value && !revealDone.value)
const calm = () => Boolean(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches)
const entering = props.entrance && !revealing.value && props.variant === 'full-art' && !locked.value && !backUp.value && Boolean(props.hero.battle) && !calm()
const phase = ref(revealing.value ? 'ready' : entering ? 'pose' : 'idle')
const telling = ref(false) // the details are filling in
if (!revealing.value) revealDone.value = true
// The full-art card's turn icons (one per face) show once the reveal is done.
const flipIcon = computed(() => props.variant === 'full-art' && canFlip.value && revealDone.value)
let revealTimer = null
const finishReveal = () => { phase.value = 'idle'; telling.value = false; revealDone.value = true; emit('revealed') }
const tellDetails = () => {
  phase.value = 'idle'
  telling.value = true
  const last = facts.value.length // the rank and whole name first, then the facts
  revealTimer = setTimeout(finishReveal, revealAt(last) + REVEAL_FADE)
}
onMounted(() => {
  if (revealing.value && calm()) finishReveal()
  else if (revealing.value && props.autoTurn) revealTimer = setTimeout(turnOver, AUTO_TURN_MS)
  else if (entering) enter()
})
// The strip is loaded first, or a slow connection would play the move unseen.
let gone = false
async function enter () {
  const strip = new Image()
  strip.src = props.hero.battle
  const wait = new Promise((resolve) => { revealTimer = setTimeout(resolve, POSE_MS) })
  const loaded = await strip.decode().then(() => true, () => false)
  await wait
  if (!gone) phase.value = loaded ? 'battle' : 'idle'
}
const faceDown = computed(() => revealing.value && (phase.value === 'ready' || phase.value === 'turn'))
const turnOver = () => {
  if (phase.value !== 'ready') return
  clearTimeout(revealTimer)
  phase.value = 'turn'
  revealTimer = setTimeout(() => {
    phase.value = 'land'
    revealTimer = setTimeout(revealHero, LAND_MS)
  }, TURN_MS)
}
const revealHero = () => {
  phase.value = 'shimmer'
  revealTimer = setTimeout(() => {
    phase.value = 'pose'
    revealTimer = setTimeout(() => { if (props.hero.battle) phase.value = 'battle'; else tellDetails() }, POSE_MS)
  }, SHIMMER_MS)
}
onBeforeUnmount(() => { gone = true; clearTimeout(revealTimer) })
// The battle strip plays once; when it ends, switch to the idle. (Scoped CSS
// renames the keyframes, so match the element, not the animation's name.)
const onSpriteEnd = (e) => {
  if (phase.value !== 'battle' || e.target !== e.currentTarget) return
  if (revealing.value && !telling.value) tellDetails()
  else phase.value = 'idle'
}
// Tapping the idling hero plays the battle move again.
const canReplay = computed(() => !locked.value && !!props.hero.battle && phase.value === 'idle' && !telling.value)
const replayBattle = () => { if (canReplay.value) phase.value = 'battle' }
const step = (i) => (revealing.value ? { '--at': `${revealAt(i)}ms` } : null)

const spriteStyle = computed(() => {
  const battle = phase.value === 'battle'
  const image = `url("${locked.value ? props.hero.silhouette : battle ? props.hero.battle : props.hero.sprite}")`
  return {
    '--k': scale.value,
    '--n': battle ? props.hero.battleFrames : props.hero.frames || 4,
    '--ms': `${battle ? props.hero.battleMs || 70 : props.hero.frameMs || 160}ms`,
    '--bx': props.hero.bodyX ?? 32,
    '--hr': props.hero.headroom ?? 0,
    '--fr': props.hero.feetRow ?? 63,
    '--img': image, // the shimmer's gleam is masked to the figure
    backgroundImage: image
  }
})
// The print behind the hero; unset values fall back to the CSS defaults.
const printStyle = computed(() => ({ '--print-opacity': props.hero.printOpacity, '--print-brightness': props.hero.printBrightness }))
// The drop shadow under the feet needs only the scale and the feet row.
const shadeStyle = computed(() => ({ '--k': scale.value, '--fr': props.hero.feetRow ?? 63 }))
</script>

<template>
  <article
    ref="root"
    class="card"
    :class="[`card--${variant}`, `card--${reading}`, heavenly ? 'card--heavenly' : 'card--earthly', { 'card--locked': locked, 'card--flippable': canFlip, 'card--reveal': revealing, 'card--telling': telling, 'card--turning': phase === 'turn', 'card--landed': reveal && phase === 'land', 'card--down': faceDown, 'card--impact': reveal && phase === 'battle' }]"
    :data-reading="reading"
  >
    <div class="flipstage">
      <i v-if="revealing" class="burst" aria-hidden="true"></i>
      <div class="flip" :class="{ 'flip--3d': canFlip, 'flip--back': canFlip && backUp }">

        <!-- FRONT -->
        <div
          v-if="renderFront"
          class="face face--front"
          :inert="frontHidden"
          :aria-hidden="frontHidden ? 'true' : null"
        >
          <!-- Full art: the print is the card, so the name plate comes first in the
               reading order and the art layer sits behind everything. There is no
               footer: the tier shows by colour and is read out in the hidden text. -->
          <template v-if="variant === 'full-art'">
            <div class="stage" role="img" :aria-label="artLabel">
              <img class="stage__print" :src="hero.print" :style="printStyle" alt="" />
              <div class="stage__halftone" aria-hidden="true"></div>
            </div>

            <div class="flow">
              <header class="plate plate--name">
                <div class="plate__text">
                  <div class="namerow">
                    <span v-if="!locked" class="nick__zh brush rv" :style="step(0)"><span class="rv__in"><HeroLine :cn="hero.nickname" :tip="hero.nicknamePinyin" :ruby="!immersive" tip-below /></span></span>
                    <h3 class="name brush rv" :style="step(0)"><span class="rv__in"><template v-if="locked">{{ msg('heroCardLockedName') }}</template><HeroLine v-else :cn="hero.name" :tip="hero.pinyin" :ruby="!immersive" tip-below /></span></h3>
                  </div>
                  <p v-if="showSub" class="pinyin rv" :style="step(0)"><span class="rv__in">{{ subline }}</span></p>
                </div>
                <span class="sr-only">{{ rankTierText }}</span>
                <span class="rank rv" :style="step(0)" aria-hidden="true"><span class="rv__in">{{ hero.rank }}</span></span>
              </header>

              <div class="figure" :class="`figure--${phase}`">
                <i v-if="!locked" class="shade" :style="shadeStyle" aria-hidden="true"></i>
                <div
                  :key="phase"
                  class="sprite"
                  :class="{ 'sprite--still': locked, 'sprite--battle': phase === 'battle', 'sprite--shimmer': phase === 'shimmer', 'sprite--hold': phase === 'land' || phase === 'pose' || faceDown, 'sprite--tappable': canReplay }"
                  :style="spriteStyle"
                  aria-hidden="true"
                  @animationend="onSpriteEnd"
                  @click.stop="replayBattle"
                ></div>
              </div>

              <div class="plate plate--info">
                <!-- Flip: a navy turn icon in the description box's bottom right corner. -->
                <button
                  v-if="flipIcon"
                  ref="flipFront"
                  type="button"
                  class="flipicon flipicon--front"
                  :class="{ 'flipbtn--new': reveal }"
                  :aria-label="t('heroCardFlip')"
                  :aria-pressed="backUp ? 'true' : 'false'"
                  @click.stop="flipFromIcon"
                ><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M18 18H9.5a5 5 0 0 1 0-10H19" /><path d="M15.5 4.5L19 8l-3.5 3.5" /></svg></button>
                <template v-if="!locked">
                  <dl class="facts">
                    <div v-for="(f, i) in facts" :key="f.key" :data-fact="f.key">
                      <dt :style="step(1 + i)">{{ f.label }}</dt>
                      <dd class="rv" :style="step(1 + i)"><div class="rv__in"><HeroLine :cn="f.cn" :pinyin="f.pinyin" :en="f.en" :ruby="!immersive" /></div></dd>
                    </div>
                  </dl>
                </template>
                <p v-else class="line">{{ lockedText }}</p>
              </div>
            </div>
          </template>

          <!-- Compact: art window on the left, text on the right. -->
          <template v-else-if="variant === 'compact'">
            <div class="window" role="img" :aria-label="artLabel">
              <img class="window__print" :src="hero.print" :style="printStyle" alt="" />
              <div class="window__halftone" aria-hidden="true"></div>
              <i v-if="!locked" class="shade" :style="shadeStyle" aria-hidden="true"></i>
              <div class="sprite" :class="{ 'sprite--still': locked }" :style="spriteStyle" aria-hidden="true"></div>
            </div>

            <div class="body">
              <header class="head">
                <div class="head__text">
                  <div class="namerow">
                    <span v-if="!locked" class="nick__zh brush"><HeroLine :cn="hero.nickname" :tip="hero.nicknamePinyin" :ruby="!immersive" tip-below /></span>
                    <h3 class="name brush"><template v-if="locked">{{ msg('heroCardLockedName') }}</template><HeroLine v-else :cn="hero.name" :tip="hero.pinyin" :ruby="!immersive" tip-below /></h3>
                  </div>
                  <p v-if="showSub" class="pinyin">{{ subline }}</p>
                </div>
                <span class="seal seal--small" aria-hidden="true">{{ hero.rank }}</span>
              </header>

              <p v-if="!locked" class="meta">
                <span v-for="f in facts" :key="f.key" class="meta__item" :data-fact="f.key">
                  <span class="sr-only">{{ f.label }}: </span>
                  <HeroLine :cn="f.cn" :pinyin="f.pinyin" :en="f.en" :ruby="!immersive" />
                </span>
              </p>
              <p v-else class="line">{{ lockedText }}</p>

              <footer class="foot">
                <span class="sr-only">{{ rankText }}</span>
                <span class="foot__rank mono" aria-hidden="true">{{ hero.rank }} / 108</span>
                <span class="foot__tier"><i class="tick" aria-hidden="true"></i><span class="brush">{{ hero.tier }}</span> {{ tierGloss }}</span>
              </footer>
            </div>
          </template>

          <!-- Framed -->
          <template v-else>
            <header class="head">
              <div class="head__text">
                <div class="namerow">
                  <span v-if="!locked" class="nick__zh brush"><HeroLine :cn="hero.nickname" :tip="hero.nicknamePinyin" :ruby="!immersive" tip-below /></span>
                  <h3 class="name brush"><template v-if="locked">{{ msg('heroCardLockedName') }}</template><HeroLine v-else :cn="hero.name" :tip="hero.pinyin" :ruby="!immersive" tip-below /></h3>
                </div>
                <p v-if="showSub" class="pinyin">{{ subline }}</p>
              </div>
              <span class="seal" aria-hidden="true">{{ hero.rank }}</span>
            </header>

            <div class="window" role="img" :aria-label="artLabel">
              <img class="window__print" :src="hero.print" :style="printStyle" alt="" />
              <div class="window__halftone" aria-hidden="true"></div>
              <i v-if="!locked" class="shade" :style="shadeStyle" aria-hidden="true"></i>
              <div class="sprite" :class="{ 'sprite--still': locked }" :style="spriteStyle" aria-hidden="true"></div>
            </div>

            <div v-if="locked" class="panel panel--empty">
              <p class="line">{{ lockedText }}</p>
            </div>
            <div v-else class="panel">
              <dl class="facts">
                <div v-for="f in facts" :key="f.key" :data-fact="f.key">
                  <dt>{{ f.label }}</dt>
                  <dd><HeroLine :cn="f.cn" :pinyin="f.pinyin" :en="f.en" :ruby="!immersive" /></dd>
                </div>
              </dl>
            </div>

            <footer class="foot">
              <span class="sr-only">{{ rankText }}</span>
              <span class="foot__rank mono" aria-hidden="true">{{ hero.rank }} / 108</span>
              <span class="foot__tier"><i class="tick" aria-hidden="true"></i><span class="brush">{{ hero.tier }}</span> {{ tierGloss }}</span>
            </footer>
          </template>
          <i v-if="phase === 'land' && revealing" class="sweep" aria-hidden="true"></i>
        </div>

        <!-- Face down, before and during the reveal: the shared card back on both
             sides, so the first pass of the turn doesn't show the hero. -->
        <template v-if="faceDown">
          <i v-for="side in ['front', 'back']" :key="side" class="cardback" :class="`cardback--${side}`" aria-hidden="true"><i class="cardback__field"><i class="cardback__seal"></i></i></i>
        </template>

        <!-- BACK: the print at full strength (no sprite, no fade, no halftone),
             then a solid plate with the name line, the story, the quote and the
             credit. Never rendered for a locked card. -->
        <div
          v-if="renderBack && !faceDown"
          class="face face--back"
          :inert="backHidden"
          :aria-hidden="backHidden ? 'true' : null"
        >
          <div class="backprint">
            <div class="backprint__art" role="img" :aria-label="msg('heroCardPrintArt')">
              <img class="backprint__img" :src="hero.print" :style="{ objectPosition: `50% ${hero.printY ?? 30}%` }" alt="" />
            </div>
            <!-- Outside the role="img" block, so it stays reachable. -->
            <button ref="expandBtn" type="button" class="expandbtn" :aria-label="t('heroCardViewPrint')" @click="openViewer">
              <svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="square" aria-hidden="true" focusable="false"><path d="M9.5 2.5h4v4M13.5 2.5 9 7M6.5 13.5h-4v-4M2.5 13.5 7 9" /></svg>
            </button>
          </div>
          <div class="plate plate--back">
            <!-- The same icon, in the same spot on the card, turns it back. -->
            <button
              v-if="flipIcon"
              ref="flipBack"
              type="button"
              class="flipicon flipicon--back"
              :class="{ 'flipbtn--new': reveal }"
              :aria-label="t('heroCardFlip')"
              :aria-pressed="backUp ? 'true' : 'false'"
              @click.stop="flipFromIcon"
            ><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M18 18H9.5a5 5 0 0 1 0-10H19" /><path d="M15.5 4.5L19 8l-3.5 3.5" /></svg></button>
            <div class="plate__text">
              <div class="namerow">
                <span v-if="!locked" class="nick__zh brush"><HeroLine :cn="hero.nickname" :tip="hero.nicknamePinyin" :ruby="!immersive" tip-below /></span>
                <h3 class="name brush"><template v-if="locked">{{ msg('heroCardLockedName') }}</template><HeroLine v-else :cn="hero.name" :tip="hero.pinyin" :ruby="!immersive" tip-below /></h3>
              </div>
              <p v-if="showSub" class="pinyin">{{ subline }}</p>
            </div>
            <p class="story" :class="{ hanzi: zh }" :lang="zh ? 'zh-Hans' : 'en'"><span class="story__text">{{ story }}</span></p>
            <figure v-if="quote" class="quote">
              <blockquote class="quote__text"><HeroLine :cn="quote.cn" :pinyin="quote.pinyin" :en="immersive ? '' : quote.en" :ruby="!immersive" /></blockquote>
              <figcaption class="quote__src" :lang="zh ? 'zh-Hans' : 'en'">{{ quoteSource }}</figcaption>
            </figure>
          </div>

          <!-- The whole print and its credit, in a native modal dialog. Escape and
               the close button close it and focus goes back to the expand button;
               a click on the backdrop (the dialog element itself) closes it too. -->
          <dialog ref="viewer" class="viewer" :aria-label="msg('heroCardPrintArt')" @click="onViewerClick" @close="expandBtn?.focus()">
            <div class="viewer__body">
              <img class="viewer__img" :src="hero.print" alt="" />
              <p v-if="printCredit" class="viewer__credit" :lang="zh ? 'zh-Hans' : 'en'">{{ printCredit }}</p>
            </div>
            <button type="button" class="viewer__close" :aria-label="t('heroCardClose')" @click="closeViewer">
              <svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="square" aria-hidden="true" focusable="false"><path d="M3 3l10 10M13 3 3 13" /></svg>
            </button>
          </dialog>
        </div>
      </div>
      <button v-if="faceDown" type="button" class="turnbtn" :aria-label="msg('heroCardReveal')" :disabled="phase === 'turn'" @click.stop="turnOver"><span class="turnbtn__hint" aria-hidden="true">{{ msg('heroCardRevealLabel') }}</span></button>
    </div>

    <template v-if="canFlip && revealDone">
      <button v-if="!flipIcon" type="button" class="flipbtn" :aria-pressed="backUp ? 'true' : 'false'" @click="flip">{{ t('heroCardFlip') }}</button>
      <span class="sr-only" role="status">{{ sideText }}</span>
    </template>
  </article>
</template>

<style scoped>
/* Tier colour: one variable the frame, seal and tick all read. */
/* The card is laid out to fixed proportions with its own reading modes, so it
   keeps the standard type sizes in 中文 mode rather than the enlarged ones in
   tokens.css (2026-11-27). */
.card:lang(zh) {
  --t-2xs: 0.625rem;
  --t-xs: 0.6875rem;
  --t-sm: 0.75rem;
  --t-sm-plus: 0.78125rem;
  --t-base-sm: 0.8125rem;
  --t-base: 0.875rem;
  --ls-tight: 0.06em;
  --ls-label: 0.12em;
  --ls-wide: 0.16em;
  --ls-widest: 0.18em;
}

.card {
  --tier: var(--c-red-solid);
  --on-tier: var(--c-on-red);
  /* Name line size, shared by nickname and name. Chosen so four plus three
   * characters fit beside the seal at each layout's width (set per layout). */
  --name-size: var(--t-xl);
  position: relative;
  display: flex;
  flex-direction: column;
  gap: var(--s-4);
  width: 100%;
  min-width: 0;
  color: var(--c-body);
}
.card--earthly {
  --tier: var(--c-ink);
  --on-tier: var(--c-on-button);
}

/* Faces: each one is the card (border, paper, hard shadow). Both sit in the
 * same grid cell so a flippable card keeps one size. */
.flipstage { perspective: 1400px; }
.flip { display: grid; width: 100%; }
.face {
  grid-area: 1 / 1;
  position: relative;
  display: flex;
  flex-direction: column;
  min-width: 0;
  color: var(--c-body);
  background-color: var(--c-panel);
  border: var(--bw-heavy) solid var(--tier);
  box-shadow: var(--shadow-hard);
}

/* Flip: a 3D turn about the vertical axis. */
.flip--3d { transform-style: preserve-3d; transition: transform 0.5s ease; }
.flip--back { transform: rotateY(180deg); }
.flip--3d .face { -webkit-backface-visibility: hidden; backface-visibility: hidden; }
.flip--3d .face--back { transform: rotateY(180deg); }
@media (prefers-reduced-motion: reduce) {
  /* No rotation: the faces swap with a short fade. */
  .flip--3d, .flip--back { transform: none; transition: none; transform-style: flat; }
  .flip--3d .face--back { transform: none; opacity: 0; visibility: hidden; }
  .flip--3d .face { transition: opacity 0.15s linear; }
  .flip--3d.flip--back .face--back { opacity: 1; visibility: visible; }
  .flip--3d.flip--back .face--front { opacity: 0; visibility: hidden; }
}

.flipbtn {
  align-self: flex-start;
  min-height: 2.75rem;
  padding: 0 var(--s-4);
  font-family: var(--f-ui);
  font-size: var(--t-body);
  font-weight: var(--w-semi);
  color: var(--c-on-button);
  background-color: var(--c-button);
  border: var(--bw-heavy) solid var(--c-ink);
  box-shadow: var(--shadow-hard);
  cursor: pointer;
}
.flipbtn[aria-pressed='true'] { color: var(--c-ink); background-color: var(--c-panel); }
/* Full art: a navy U-turn arrow ("see the other side"), no button chrome,
 * in the description box's bottom right corner on the front and the same
 * spot on the back. After a reveal it fades in once the
 * name and facts have filled in. */
.card--full-art .plate--info, .card--full-art .plate--back { position: relative; }
.flipicon {
  position: absolute;
  right: var(--s-1);
  z-index: 4;
  display: grid;
  place-items: center;
  width: 2rem;
  height: 2rem;
  padding: 0;
  color: var(--c-ink);
  background: none;
  border: 0;
  line-height: 0;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}
.flipicon--front { right: calc(-1 * var(--s-1)); bottom: calc(-1 * var(--s-1)); }
/* The facts keep clear of it: on any card that can flip, the description
 * box always holds back a strip the icon's width down its right side, so no
 * line reaches the icon and nothing reflows when it arrives after a reveal. */
.card--full-art.card--flippable .plate--info { padding-right: calc(var(--s-1) + 2rem); }
/* On the back it sits in the very same spot on the card, so it doesn't move
 * when the card turns: the description box's inset from the card's edge, its
 * border (1.5px, drawn as 1), less the var(--s-1) by which the icon's empty
 * margin hangs over the corner. The last words of the back run round it: the quote stops short of it, and a story with no quote under it
 * wraps round it (a float as tall as the text, open only at its foot). */
.flipicon--back { bottom: calc(var(--plate-inset) + 1px - var(--s-1)); right: calc(var(--plate-inset) + 1px - var(--s-1)); }
.card--full-art.card--flippable .plate--back .quote { padding-right: 1.875rem; }
.card--full-art.card--flippable .story:last-child { display: flex; }
.card--full-art.card--flippable .story:last-child .story__text::before {
  content: '';
  float: right;
  width: 1.875rem;
  height: 100%;
  shape-outside: inset(calc(100% - 1.875rem) 0 0);
}
/* The browser sizes the box before the text wraps round the float, so hold
 * back the room the wrap will need, or a last line could fall off the card. */
.card--full-art.card--flippable .story:last-child .story__text::after { content: ''; display: inline-block; width: 8rem; }
/* Stays navy when hovered or tapped (a phone keeps hover after a tap). */
.flipicon:focus-visible { outline: 2px solid var(--c-ink); outline-offset: -2px; }
.flipbtn:focus-visible { outline: 2px solid var(--c-red); outline-offset: 2px; }
.flipbtn--new { animation: icon-in 450ms ease-out both; }
@keyframes icon-in { from { opacity: 0; } }

/* Shared pieces ------------------------------------------------------- */
.name { margin: 0; font-size: var(--name-size); line-height: var(--lh-tight); font-weight: var(--w-body); color: var(--c-ink); }
.pinyin { margin: 0; font-size: var(--t-base); line-height: var(--lh-snug); }

/* The rank seal encodes the tier with 天圆地方 (heaven round, earth square):
 * a round vermilion seal for a Heavenly Spirit (天罡), a square navy seal for an
 * Earthly Fiend (地煞), the rank number centred on top. The circle is the one
 * allowed exception to the square-corners rule. */
.seal {
  flex: none;
  display: grid;
  place-items: center;
  width: 2.75rem;
  height: 2.75rem;
  padding: 0;
  border-radius: 0;
  background-color: var(--tier);
  color: var(--on-tier);
  border: var(--bw-hair) solid var(--c-ink-edge);
  box-shadow: 2px 2px 0 var(--c-shadow-hard);
  font-family: var(--f-display);
  font-size: var(--t-lead);
  font-weight: var(--w-black);
  font-variant-numeric: tabular-nums;
  line-height: 1;
}
.card--heavenly .seal { border-radius: 50%; }
/* Full art shows the rank as a small plain number in the name plate's top
 * right corner, in the frame's color, not a seal. */
.rank {
  position: absolute;
  top: 5px;
  right: 7px;
  color: var(--tier);
  font-family: var(--f-display);
  font-size: var(--t-sm);
  font-weight: var(--w-black);
  font-variant-numeric: tabular-nums;
  line-height: 1;
}
.seal--small { width: 2rem; height: 2rem; font-size: var(--t-body); }

/* Nickname then name, one title (大刀关胜): same size, colour and font, a small
 * gap between, one line, never wraps. */
.namerow { display: flex; flex-wrap: nowrap; align-items: baseline; gap: 0 var(--s-1); white-space: nowrap; min-width: 0; }
.nick__zh { flex: none; font-size: var(--name-size); line-height: var(--lh-tight); color: var(--c-ink); }
/* The name line's pinyin pop-ups (HeroLine) keep the brush face and tight leading. */
.nick__zh, .name { --hl-zh-font: var(--f-brush); --hl-zh-lh: var(--lh-tight); }
.namerow .name { flex: none; }
.pinyin { letter-spacing: 0; }

/* The quote, on the back: Chinese, English (when guided), then the source. */
.quote { display: flex; flex-direction: column; gap: 2px; margin: 0; padding-left: var(--s-2); border-left: var(--bw-heavy) solid var(--tier); }
.quote__text { margin: 0; font-size: var(--t-base); line-height: var(--lh-snug); color: var(--c-ink); --hl-en-size: var(--t-sm); }
.quote__src { font-size: var(--t-xs); line-height: var(--lh-snug); color: var(--c-muted); }

/* Three compact fact rows: label, the Chinese, then the English (muted, small)
 * on the same line; the English wraps beneath only when it must. */
.facts { display: grid; gap: 3px; margin: 0; --hl-dir: row; --hl-en-size: var(--t-xs); --hl-en-color: var(--c-muted); }
.facts > div { display: grid; grid-template-columns: 4rem 1fr; gap: var(--s-2); align-items: baseline; }
.facts dt { font-size: var(--t-xs); line-height: var(--lh-snug); color: var(--c-muted); }
.facts dd { margin: 0; font-size: var(--t-base-sm); line-height: var(--lh-snug); color: var(--c-ink); min-width: 0; }

.line { margin: 0; font-size: var(--t-base); line-height: var(--lh-snug); color: var(--c-body); }
.meta { display: flex; flex-wrap: wrap; gap: var(--s-1) var(--s-3); margin: 0; font-size: var(--t-base-sm); line-height: var(--lh-snug); color: var(--c-ink); --hl-en-size: var(--t-xs); }
.meta__item { min-width: 0; }

.foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--s-2);
  font-size: var(--t-sm);
  color: var(--c-ink);
}
.foot__rank { font-weight: var(--w-semi); }
.foot__tier { display: inline-flex; align-items: center; gap: var(--s-1); }
.foot__tier .brush { font-size: var(--t-body); }
.tick { display: inline-block; width: 0.625rem; height: 0.625rem; background-color: var(--tier); border: var(--bw-hair) solid var(--c-ink); }

.sr-only {
  position: absolute;
  width: 1px; height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}

/* Sprite: a strip of --n 64px frames (default 4), shown at a whole-number
 * scale --k and stepped across with background-position, --ms a frame (160ms
 * unless the hero sets frameMs). CSS only. */
.sprite {
  --n: 4;
  --bx: 32;
  --hr: 0;
  flex: none;
  width: calc(64px * var(--k));
  height: calc(64px * var(--k));
  background-repeat: no-repeat;
  background-size: calc(var(--n) * 64px * var(--k)) calc(64px * var(--k));
  background-position: 0 0;
  image-rendering: pixelated;
  animation: idle calc(var(--n) * var(--ms, 160ms)) steps(var(--n)) infinite;
  /* Centre on the body, not body plus weapon (whole sprite pixels, so it stays
   * crisp), and let the empty top rows hang above the box. */
  transform: translateX(calc((32 - var(--bx)) * var(--k) * 1px));
  margin-top: calc(var(--hr) * var(--k) * -1px);
}
.sprite--still {
  background-size: calc(64px * var(--k)) calc(64px * var(--k));
  animation: none;
}
@keyframes idle {
  from { background-position: 0 0; }
  to { background-position: calc(var(--n) * -64px * var(--k)) 0; }
}
@media (prefers-reduced-motion: reduce) {
  .sprite { animation: none; }
}

/* Reveal: the card lies face down, then lifts, turns over and lands face up.
 * The back is the same for every hero: paper with two navy lines (navy with
 * cream lines in dark mode) and 好 as a stamped red seal (scripts/card-back-seal.py).
 * The seal is drawn at 540px, for sharp edges on phones with 3x screens. */
.cardback {
  grid-area: 1 / 1;
  aspect-ratio: 63 / 88;
  display: block;
  box-sizing: border-box;
  padding: 8px;
  background: var(--paper);
  border: 4px solid var(--ink);
  box-shadow: var(--shadow-hard);
  -webkit-backface-visibility: hidden;
  backface-visibility: hidden;
}
.cardback--front { transform: translateZ(1px); }
.cardback--back { transform: rotateY(180deg) translateZ(1px); }
.cardback__field { display: grid; place-items: center; height: 100%; box-sizing: border-box; border: 4px solid var(--ink); }
/* The seal image is only the red. --stamp fills in behind its middle block, so
 * the character stays cream in dark mode instead of turning navy. */
.cardback__seal {
  width: 180px;
  height: 180px;
  background:
    url('../assets/sprites/card-back-seal.png') center / 100% 100% no-repeat,
    linear-gradient(var(--stamp), var(--stamp)) center / 77% 77% no-repeat;
}
.turnbtn { position: absolute; inset: 0; z-index: 7; padding: 0; background: none; border: 0; cursor: pointer; -webkit-tap-highlight-color: transparent; }
.turnbtn:focus-visible { outline: 3px solid var(--c-red); outline-offset: 6px; }
.turnbtn__hint {
  position: absolute;
  left: 50%;
  top: 79%;
  translate: -50% -50%;
  padding: var(--s-2) var(--s-4);
  font-family: var(--f-label);
  font-size: var(--t-base);
  font-weight: var(--w-black);
  white-space: nowrap;
  color: var(--ink);
  background: var(--paper);
  border: 4px solid var(--ink);
  animation: hint-in 300ms steps(3) 2.4s backwards;
}
.card--turning .turnbtn__hint { visibility: hidden; }
@keyframes hint-in { from { opacity: 0; } }
.flipstage { position: relative; --paper: var(--c-ground); --ink: var(--c-ink); --stamp: var(--paper); }
[data-theme='dark'] .flipstage { --paper: var(--c-panel); --stamp: var(--c-ink); }
.card--down .flip { transform: rotateY(180deg); transition: none; animation: card-wait 3.2s ease-in-out infinite; }
.card--landed .flip { transition: none; }
/* Two halves: the first brings the back round again (full turn), the second
 * lands the front. A front cover hides the hero until it has gone past. */
.card--turning .flip { animation: card-turn 1500ms both; }
.card--turning .cardback--front { animation: cover-off 1500ms step-end both; }
/* Every step lists the same functions, or the browser takes the short way round. */
@keyframes card-wait {
  0%, 100% { transform: translateY(0) scale(1) rotateY(174deg); }
  50% { transform: translateY(-6px) scale(1) rotateY(186deg); }
}
@keyframes card-turn {
  0% { transform: translateY(0) scale(1) rotateY(180deg); animation-timing-function: ease-out; }
  12% { transform: translateY(0) scale(0.94) rotateY(165deg); animation-timing-function: cubic-bezier(0.5, 0, 0.8, 0.7); }
  50% { transform: translateY(-14px) scale(1.06) rotateY(540deg); animation-timing-function: cubic-bezier(0.15, 0.6, 0.3, 1); }
  90% { transform: translateY(-4px) scale(1.04) rotateY(726deg); animation-timing-function: ease-in; }
  100% { transform: translateY(0) scale(1) rotateY(720deg); }
}
@keyframes cover-off { 0% { visibility: visible; } 50%, 100% { visibility: hidden; } }
/* Light behind the card in the tier's color, brightest as the front comes round. */
.burst {
  --ray: #FFB03B;
  position: absolute;
  inset: 4%;
  background: var(--ray);
  box-shadow: 0 0 50px 34px var(--ray);
  opacity: 0;
}
.card--earthly .burst { --ray: #7FB4F5; }
.card--turning .burst { animation: burst 1500ms ease-in both; }
.card--landed .burst { animation: burst-out 700ms ease-out both; }
@keyframes burst { 0%, 40% { opacity: 0; transform: scale(0.8); } 100% { opacity: 0.9; transform: none; } }
@keyframes burst-out { from { opacity: 0.9; } to { opacity: 0; transform: scale(1.12); } }
.sweep {
  position: absolute;
  inset: 0;
  z-index: 5;
  pointer-events: none;
  background: linear-gradient(110deg, transparent 40%, rgb(255 255 255 / 0.75) 50%, transparent 60%) no-repeat 0 0 / 300% 100%;
  animation: gleam 650ms ease-out both;
}
@keyframes gleam { from { background-position: 100% 0; } to { background-position: 0 0; } }
/* The text boxes are empty until the words come: each value (.rv__in) fades in
 * at its start time (--at, set by the script), and each fact's label with it.
 * Everything keeps its place throughout, so nothing moves. */
.card--reveal :is(.rv > .rv__in, dt) { opacity: 0; }
.card--telling :is(.rv > .rv__in, dt) { animation: rv-in 550ms ease-out var(--at) both; }
/* The hero isn't there until the shimmer. */
.card--reveal :is(.figure--ready, .figure--turn, .figure--land) :is(.sprite, .shade) { visibility: hidden; }
.sprite--tappable { cursor: pointer; }
.sprite--battle { z-index: 3 !important; animation-iteration-count: 1; }
.sprite--hold { animation: none; }
/* Shimmer: the idle's first frame (the rest pose the battle move starts from),
 * white, flickering brighter, then color floods in over the last third. The
 * gleam is a bright band masked to the figure's own pixels. */
.sprite--shimmer {
  position: relative;
  animation: shimmer 1600ms ease-in both;
}
.sprite--shimmer::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(105deg, transparent 35%, rgb(255 255 255 / 0.95) 50%, transparent 65%) no-repeat;
  background-size: 300% 100%;
  -webkit-mask: var(--img) 0 0 / calc(var(--n) * 64px * var(--k)) calc(64px * var(--k)) no-repeat;
  mask: var(--img) 0 0 / calc(var(--n) * 64px * var(--k)) calc(64px * var(--k)) no-repeat;
  animation: gleam 700ms ease-in-out 350ms 2 both;
}
@keyframes shimmer {
  0% { opacity: 0; filter: brightness(0) invert(1); }
  15% { opacity: 1; filter: brightness(0) invert(1) drop-shadow(0 0 6px rgb(255 255 255 / 0.9)); }
  30% { filter: brightness(0) invert(0.85) drop-shadow(0 0 2px rgb(255 255 255 / 0.6)); }
  45% { filter: brightness(0) invert(1) drop-shadow(0 0 8px rgb(255 255 255 / 1)); }
  65% { opacity: 1; filter: brightness(0) invert(0.9) drop-shadow(0 0 4px rgb(255 255 255 / 0.8)); }
  100% { opacity: 1; filter: brightness(1) invert(0) drop-shadow(0 0 0 rgb(255 255 255 / 0)); }
}
.card--impact { animation: rv-jolt 260ms ease-out; }
@keyframes rv-in {
  from { opacity: 0; transform: translateY(2px); }
  to { opacity: 1; transform: none; }
}
@keyframes rv-jolt {
  0%, 100% { transform: none; }
  20% { transform: translate(-3px, 2px); }
  45% { transform: translate(3px, -1px); }
  70% { transform: translate(-1px, 1px); }
}
@media (prefers-reduced-motion: reduce) {
  .sprite--shimmer, .sprite--shimmer::after, .flipbtn--new, .doors, .doors * { animation: none; }
  .card--reveal .rv::before { content: none; }
  .card--reveal .rv > .rv__in, .card--reveal dt { animation: none; }
}

/* Art windows ----------------------------------------------------------- */
/* The front print is washed back to 40% over the paper so the sprite stands
 * out; locked cards fade it further. */
.window {
  position: relative;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  overflow: hidden;
  background-color: var(--c-ground);
  border: var(--bw-frame) solid var(--c-ink);
}
.window__print, .stage__print {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: 50% 30%;
  opacity: var(--print-opacity, 0.4);
  filter: brightness(var(--print-brightness, 1));
}
.window__halftone, .stage__halftone {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background-image: radial-gradient(circle, color-mix(in srgb, var(--c-ink) 12%, transparent) 0.9px, transparent 1px);
  background-size: 4px 4px;
  mix-blend-mode: multiply;
}
.window .sprite { position: relative; margin-bottom: var(--s-2); }
.window .shade { --base: var(--s-2); }
/* Drop shadow under the feet: a flat translucent navy ellipse, 24 x 4 frame
 * pixels, on the card's centre line (the sprite is shifted so the body sits
 * there), its centre at the feet row. --base is where the sprite's bottom edge
 * sits above the bottom of the container (set per layout). */
.shade {
  --base: 0px;
  position: absolute;
  z-index: 0;
  left: 50%;
  bottom: calc(var(--base) + (63 - var(--fr)) * var(--k) * 1px + var(--k) * 0.5px - var(--k) * 2px);
  width: calc(24px * var(--k));
  height: calc(4px * var(--k));
  transform: translateX(-50%);
  border-radius: 50%;
  background-color: rgba(27, 33, 64, 0.45);
  pointer-events: none;
}
.window .sprite { z-index: 1; }

.card--locked .window__print,
.card--locked .stage__print { opacity: 0.18; filter: saturate(0.4); }
.card--locked .sprite { opacity: 0.9; }

/* Back ------------------------------------------------------------------ */
.face--back { overflow: hidden; }
.backprint { position: relative; flex: 1; min-height: 4.5rem; background-color: var(--c-sunk); }
.backprint__art { position: absolute; inset: 0; }
.backprint__img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 1; }
.plate--back {
  display: flex;
  flex-direction: column;
  gap: var(--s-2);
  padding: var(--s-3);
  background-color: var(--c-panel);
  border-top: var(--bw-heavy) solid var(--tier);
}
.story { margin: 0; max-width: none; font-size: var(--t-base-sm); line-height: 1.5; }
.story.hanzi { color: var(--c-body); }

/* Expand button: a small paper square with the hard shadow, bottom-right of the print band. */
.expandbtn {
  position: absolute;
  right: var(--s-2);
  bottom: var(--s-2);
  display: grid;
  place-items: center;
  width: 2rem;
  height: 2rem;
  padding: 0;
  color: var(--c-ink);
  background-color: var(--c-panel);
  border: var(--bw-rule) solid var(--c-ink);
  border-radius: 0;
  box-shadow: 2px 2px 0 var(--c-shadow-hard);
  cursor: pointer;
}
.expandbtn:hover { background-color: var(--c-ground); }
.expandbtn:active { transform: translate(1px, 1px); box-shadow: 1px 1px 0 var(--c-shadow-hard); }

/* Print viewer: the print whole, its credit beneath, a close button. */
.viewer {
  position: fixed;
  inset: 0;
  margin: auto;
  box-sizing: border-box;
  width: min(94vw, 1200px);
  height: min(92vh, 900px);
  max-width: none;
  max-height: none;
  padding: 0;
  overflow: hidden;
  color: var(--c-body);
  background-color: var(--c-panel);
  border: var(--bw-heavy) solid var(--c-ink);
  box-shadow: var(--shadow-hard);
}
.viewer[open] { display: flex; flex-direction: column; }
.viewer::backdrop { background-color: rgba(27, 33, 64, 0.72); }
.viewer__body { display: flex; flex: 1; flex-direction: column; gap: var(--s-3); min-height: 0; padding: var(--s-3); }
.viewer__img { flex: 1; width: 100%; min-height: 0; object-fit: contain; background-color: var(--c-sunk); }
.viewer__credit { margin: 0; max-width: none; padding-right: 3rem; font-size: var(--t-sm); line-height: var(--lh-snug); color: var(--c-muted); }
.viewer__close {
  position: absolute;
  right: var(--s-3);
  bottom: var(--s-3);
  display: grid;
  place-items: center;
  width: 2.75rem;
  height: 2.75rem;
  padding: 0;
  color: var(--c-on-button);
  background-color: var(--c-button);
  border: var(--bw-heavy) solid var(--c-ink);
  border-radius: 0;
  box-shadow: 2px 2px 0 var(--c-shadow-hard);
  cursor: pointer;
}

/* Trading-card proportions (63:88, as Pokémon and Magic: The Gathering) for
 * both faces of the portrait layouts. min-height 0 and overflow hidden stop
 * content from stretching the face. */
.card--framed .face, .card--full-art .face { aspect-ratio: 63 / 88; min-height: 0; overflow: hidden; }

/* A: framed ------------------------------------------------------------- */
.card--framed { max-width: 320px; --name-size: var(--t-xl); --head-h: 4.25rem; --art-h: 12rem; }
.card--framed .face--front { gap: var(--s-2); padding: var(--s-3); }
.card--framed .head { flex: none; box-sizing: border-box; height: var(--head-h); display: flex; align-items: flex-start; justify-content: space-between; gap: var(--s-3); padding-bottom: var(--s-2); border-bottom: var(--bw-rule) solid var(--c-rule); }
.card--framed .window { flex: none; box-sizing: border-box; height: var(--art-h); }
/* The frame's empty bottom rows already clear the shadow, so no extra margin.
 * 12rem holds the 4x figure's 43 drawn rows (172px) inside the 4px frame. */
.card--framed .window .sprite { margin-bottom: 0; }
.card--framed .window .shade { --base: 0px; }
.card--framed .panel { display: flex; flex: 1; min-height: 0; flex-direction: column; justify-content: center; gap: var(--s-3); padding: 6px var(--s-3); background-color: var(--c-ground); border: var(--bw-rule) solid var(--c-rule); }
.card--framed .facts { gap: 2px; }
.card--framed .panel--empty { align-items: center; justify-content: center; }
.card--framed .foot { flex: none; padding-top: var(--s-1); border-top: var(--bw-rule) solid var(--c-rule); }

/* B: full art ----------------------------------------------------------- */
/* --plate-inset: the strip of print left between the text boxes and the frame. */
/* One color for every hero for now, not red for Heavenly and navy for Earthly
 * (Emily, 2026-12-29): remove --tier here to bring the tiers back. */
.card--full-art { --tier: var(--c-ink); --plate-inset: var(--s-3); max-width: 320px; --name-size: var(--t-lg); --name-h: 4rem; --art-h: 14rem; }
.card--full-art .face { overflow: hidden; background-color: var(--c-band); border-width: var(--bw-frame); }
.card--full-art .face--back { background-color: var(--c-panel); }
.card--full-art .stage { position: absolute; inset: 0; background-color: var(--c-ground); }
/* Dark mode keeps the art on light paper, like the collection's small cards: the
 * sprites are drawn for it, and navy ones vanish on navy (Emily, 2026-12-27). */
[data-theme='dark'] .card--full-art .stage { background-color: #FAF5EA; }
[data-theme='dark'] .card--full-art .stage__halftone { background-image: radial-gradient(circle, rgb(27 33 64 / 0.12) 0.9px, transparent 1px); }
.card--full-art .flow {
  position: relative;
  z-index: 1;
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--s-2);
  min-height: 0;
  padding: var(--plate-inset);
}
.plate {
  position: relative;
  z-index: 2;
  background-color: var(--c-panel);
  border: var(--bw-rule) solid var(--c-ink);
}
.card--full-art .plate--back { border: 0; border-top: var(--bw-heavy) solid var(--tier); }
.card--full-art .plate--name { position: relative; flex: none; box-sizing: border-box; height: var(--name-h); display: flex; align-items: center; justify-content: space-between; gap: var(--s-3); padding: 6px var(--s-3); }
.card--full-art .plate__text { display: flex; flex-direction: column; gap: var(--s-1); min-width: 0; }
.plate--back .plate__text { display: flex; flex-direction: column; gap: var(--s-1); }
/* The figure takes what the plates leave. The sprite's empty headroom rows hang
 * above it, behind the name plate (the plates sit above, z-index 2). */
/* Gives up a little height when the facts need six lines (Wu Song), so the
 * hero moves up rather than the facts running out of their box. */
.card--full-art .figure { position: relative; flex: 0 1 var(--art-h); box-sizing: border-box; min-height: 0; display: flex; align-items: flex-end; justify-content: center; }
.card--full-art .figure .sprite { position: relative; z-index: 1; }
.card--full-art .figure .shade { --base: 0px; }
.card--full-art .plate--info { display: flex; flex: 1 0 auto; flex-direction: column; justify-content: center; gap: var(--s-3); min-height: 0; padding: var(--s-2) var(--s-3); }
.card--full-art .pinyin { font-size: var(--t-sm); }
.card--full-art .plate--back { z-index: auto; }

/* C: compact ------------------------------------------------------------ */
.card--compact { max-width: 420px; --name-size: var(--t-lead); }
.card--compact .face--front { min-height: 11.25rem; flex-direction: row; gap: var(--s-3); padding: var(--s-3); }
.card--compact .window { flex: none; width: 9rem; height: 9rem; align-self: flex-start; border-width: var(--bw-heavy); }
.card--compact .window .sprite { margin-bottom: 0.25rem; }
.card--compact .window .shade { --base: 0.25rem; }
.card--compact .body { display: flex; flex: 1; flex-direction: column; gap: var(--s-1); min-width: 0; }
.card--compact .head { display: flex; align-items: flex-start; justify-content: space-between; gap: var(--s-2); }
.card--compact .pinyin { font-size: var(--t-sm); }
.card--compact .line { font-size: var(--t-sm); }
.card--compact .foot { flex-wrap: wrap; margin-top: auto; padding-top: var(--s-1); }
.card--compact .foot__rank, .card--compact .foot__tier { white-space: nowrap; }

@media (max-width: 420px) {
  .card--compact .face--front { gap: var(--s-2); padding: var(--s-2); }
}
</style>
