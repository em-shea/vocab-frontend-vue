<script setup>
import { computed, ref } from 'vue'
import HeroCard from '../components/HeroCard.vue'
import songPrint from '../assets/prints/heroes/song-jiang.jpg'
import wuyPrint from '../assets/prints/heroes/wu-yong.jpg'
import linPrint from '../assets/prints/heroes/lin-chong.jpg'
import luPrint from '../assets/prints/heroes/lu-zhishen.jpg'
import wuPrint from '../assets/prints/heroes/wu-song.jpg'
import liPrint from '../assets/prints/heroes/li-kui.jpg'
import yanPrint from '../assets/prints/heroes/yan-qing.jpg'
import huPrint from '../assets/prints/heroes/hu-sanniang.jpg'
import songIdle from '../assets/sprites/song-jiang-idle-card.png'
import wuyIdle from '../assets/sprites/wu-yong-idle-card.png'
import linIdle from '../assets/sprites/lin-chong-idle-card.png'
import luIdle from '../assets/sprites/lu-zhishen-idle-card.png'
import wuIdle from '../assets/sprites/wu-song-idle-card.png'
import liIdle from '../assets/sprites/li-kui-idle-card.png'
import yanIdle from '../assets/sprites/yan-qing-idle-card.png'
import huIdle from '../assets/sprites/hu-sanniang-idle-card.png'
import songBattle from '../assets/sprites/song-jiang-battle.png'
import wuyBattle from '../assets/sprites/wu-yong-battle.png'
import linBattle from '../assets/sprites/lin-chong-battle.png'
import luBattle from '../assets/sprites/lu-zhishen-battle.png'
import wuBattle from '../assets/sprites/wu-song-battle.png'
import liBattle from '../assets/sprites/li-kui-battle.png'
import yanBattle from '../assets/sprites/yan-qing-battle.png'
import huBattle from '../assets/sprites/hu-sanniang-battle.png'

// Internal preview: the "new hero revealed" moment on the full-art card, with
// the eight pilot heroes' real sprites, battle moves and prints. Headings here
// are hard-coded English. Art comes from tools/sprites/export_card.py, which
// also printed the placement fields below. The card text is the settled text
// in tools/sprites/input/hero-text-*.md (1 Dec 2026): stories name no other
// hero, since the player may not have collected them yet. Fact pinyin is the
// characters' readings; the quotes have none yet. No Chinese stories have been
// written, so the back says so in Chinese.

// Shared by every pilot: the idle runs at 80 ms a frame, the battle is 17
// frames at 70 ms, and the feet stand on row 61 of the 64px frame. Idles are
// 10 frames, except Song Jiang's 80, where the banner's flutter runs on its own beat.
const art = { frames: 10, frameMs: 80, battleFrames: 17, battleMs: 70, feetRow: 61 }
const printCredit = {
  en: 'Utagawa Kuniyoshi, One Hundred and Eight Heroes of the Popular Water Margin, c. 1827–1830. Public domain.',
  cn: '歌川国芳，《通俗水浒传豪杰百八人之一个》，约 1827–1830 年。公有领域。'
}
const storyToCome = '中文故事待补。'
const chapter = (n, cn) => ({ sourceEn: `Chapter ${n}`, sourceCn: `第${cn}回` })

const heroes = [
  {
    ...art,
    frames: 80,
    rank: 1,
    tier: '天罡',
    name: '宋江',
    pinyin: 'Sòng Jiāng',
    nameEn: 'Song Jiang',
    nickname: '及时雨',
    nicknamePinyin: 'Jíshíyǔ',
    nicknameEn: 'Timely Rain',
    star: { cn: '天魁星', pinyin: 'tiān kuí / xīng', en: 'the Leader Star' },
    // The text gives no signature weapon, only the 朴刀 he sometimes carries
    // when traveling; the sprite carries the 替天行道 banner.
    weapon: { cn: '朴刀', pinyin: 'pō dāo', en: 'long-handled saber' },
    background: { cn: '郓城县押司', pinyin: 'Yùn chéng xiàn / yā sī', en: 'clerk of the Yuncheng County office' },
    story: {
      en: 'A county clerk famed for generosity, Song Jiang tipped off Chao Gai\'s band before their arrest and killed his concubine Yan Poxi to protect the secret. Exiled to Jiangzhou, he wrote a rebel poem on a tavern wall. Liangshan\'s heroes stormed the execution ground and carried him to the marsh.',
      cn: storyToCome
    },
    quote: {
      cn: '他时若遂凌云志，敢笑黄巢不丈夫。',
      en: 'If one day I achieve my soaring ambition, I\'ll laugh at Huang Chao for being no real man.',
      ...chapter(39, '三十九')
    },
    printCredit,
    print: songPrint,
    sprite: songIdle,
    battle: songBattle,
    // Centred on the frame, not on his body (36): with the banner beside him,
    // body-centred sat him off to the left (Emily, 9 Dec 2026).
    bodyX: 32,
    headroom: 21
  },
  {
    ...art,
    rank: 3,
    tier: '天罡',
    name: '吴用',
    pinyin: 'Wú Yòng',
    nameEn: 'Wu Yong',
    nickname: '智多星',
    nicknamePinyin: 'Zhìduōxīng',
    nicknameEn: 'Resourceful Star',
    star: { cn: '天机星', pinyin: 'tiān jī / xīng', en: 'the Knowledge Star' },
    weapon: { cn: '铜链', pinyin: 'tóng liàn', en: 'a pair of copper chains' },
    background: { cn: '村学究', pinyin: 'cūn / xué jiū', en: 'village schoolteacher' },
    story: {
      en: 'A village schoolteacher with a strategist\'s mind, Wu Yong planned the theft of the Grand Tutor\'s birthday treasure with Chao Gai. When the plot was exposed, he led the band into Liangshan Marsh, where the jealous chief Wang Lun was overthrown and the newcomers took charge.',
      cn: storyToCome
    },
    quote: {
      cn: '谋略敢欺诸葛亮，陈平岂敌才能。略施小计鬼神惊。',
      en: 'His schemes would outwit Zhuge Liang; even Chen Ping could not match his talent. With one small ploy he startles gods and ghosts.',
      ...chapter(14, '十四')
    },
    printCredit,
    print: wuyPrint,
    sprite: wuyIdle,
    battle: wuyBattle,
    bodyX: 32,
    headroom: 22
  },
  {
    ...art,
    rank: 6,
    tier: '天罡',
    name: '林冲',
    pinyin: 'Lín Chōng',
    nameEn: 'Lin Chong',
    nickname: '豹子头',
    nicknamePinyin: 'Bàozitóu',
    nicknameEn: 'Panther Head',
    star: { cn: '天雄星', pinyin: 'tiān xióng / xīng', en: 'the Majestic Star' },
    weapon: { cn: '丈八蛇矛', pinyin: 'zhàng bā / shé máo', en: 'eighteen-foot serpent spear' },
    background: { cn: '八十万禁军枪棒教头', pinyin: 'bā shí wàn / jìn jūn / qiāng bàng / jiào tóu', en: 'arms instructor to the 800,000-strong Imperial Guards' },
    story: {
      en: 'Gao Qiu\'s adopted son lusted after Lin Chong\'s wife, so Gao framed him and exiled him to Cangzhou. After his enemies burned the fodder depot to kill him, Lin Chong slew them in the snow. A noble patron\'s letter sent him to Liangshan, where he later killed Wang Lun.',
      cn: storyToCome
    },
    quote: {
      cn: '仗义是林冲，为人最朴忠。',
      en: 'Righteous is Lin Chong, a man most plain and loyal.',
      ...chapter(11, '十一')
    },
    printCredit,
    print: linPrint,
    sprite: linIdle,
    battle: linBattle,
    bodyX: 33,
    headroom: 22
  },
  {
    ...art,
    rank: 13,
    tier: '天罡',
    name: '鲁智深',
    pinyin: 'Lǔ Zhìshēn',
    nameEn: 'Lu Zhishen',
    nickname: '花和尚',
    nicknamePinyin: 'Huāhéshang',
    nicknameEn: 'Flowery Monk',
    star: { cn: '天孤星', pinyin: 'tiān gū / xīng', en: 'the Solitary Star' },
    weapon: { cn: '浑铁禅杖', pinyin: 'hún tiě / chán zhàng', en: 'solid-iron monk\'s staff' },
    background: { cn: '经略府提辖', pinyin: 'jīng lüè fǔ / tí xiá', en: 'garrison major in the Weizhou Military Commission' },
    story: {
      en: 'Lu Da killed a bullying butcher with three punches and fled to Mount Wutai as the monk Lu Zhishen. Too wild for the monastery, he saved a sworn brother from murder, then held Twin Dragon Mountain with fellow outlaws before joining Liangshan after the Qingzhou campaign.',
      cn: storyToCome
    },
    quote: {
      cn: '钱塘江上潮信来，今日方知我是我。',
      en: 'On the Qiantang the tide comes in as promised; today at last I know that I am I.',
      ...chapter(119, '一百一十九')
    },
    printCredit,
    print: luPrint,
    sprite: luIdle,
    battle: luBattle,
    bodyX: 34,
    headroom: 23
  },
  {
    ...art,
    rank: 14,
    tier: '天罡',
    name: '武松',
    pinyin: 'Wǔ Sōng',
    nameEn: 'Wu Song',
    nickname: '行者',
    nicknamePinyin: 'Xíngzhě',
    nicknameEn: 'Pilgrim',
    star: { cn: '天伤星', pinyin: 'tiān shāng / xīng', en: 'the Harm Star' },
    weapon: { cn: '雪花镔铁戒刀', pinyin: 'xuě huā / bīn tiě / jiè dāo', en: 'a pair of snowflake-steel monk\'s sabers' },
    background: { cn: '阳谷县步兵都头', pinyin: 'Yáng gǔ xiàn / bù bīng / dū tóu', en: 'infantry constable of Yanggu County' },
    story: {
      en: 'A fighter from Qinghe who killed a tiger with his fists on Jingyang Ridge. Avenging his murdered brother sent him into exile; after a bloody night at Mandarin Duck Tower, a tavern keeper disguised him as a pilgrim-monk and sent him to Twin Dragon Mountain, which later joined Liangshan.',
      cn: storyToCome
    },
    quote: {
      cn: '杀人者，打虎武松也！',
      en: 'The killer is Wu Song, the tiger-slayer!',
      ...chapter(31, '三十一')
    },
    printCredit,
    print: wuPrint,
    sprite: wuIdle,
    battle: wuBattle,
    bodyX: 32,
    headroom: 23
  },
  {
    ...art,
    rank: 22,
    tier: '天罡',
    name: '李逵',
    pinyin: 'Lǐ Kuí',
    nameEn: 'Li Kui',
    nickname: '黑旋风',
    nicknamePinyin: 'Hēixuànfēng',
    nicknameEn: 'Black Whirlwind',
    star: { cn: '天杀星', pinyin: 'tiān shā / xīng', en: 'the Killer Star' },
    weapon: { cn: '两把板斧', pinyin: 'liǎng bǎ / bǎn fǔ', en: 'a pair of broad axes' },
    background: { cn: '江州小牢子', pinyin: 'Jiāng zhōu / xiǎo / láo zi', en: 'junior jailer in Jiangzhou' },
    story: {
      en: 'A hulking, hot-headed junior jailer in Jiangzhou, who had fled home after killing a man. He took at once to a famous exile in the prison. When that exile and the warden faced execution, he leapt into the square swinging two axes, and followed the rescuers to Liangshan.',
      cn: storyToCome
    },
    quote: {
      cn: '这个是小弟身边牢里一个小牢子，姓李名逵，祖贯是沂州沂水县百丈村人氏。',
      en: 'This is a junior jailer of mine, Li Kui by name, from Baizhang Village in Yishui County, Yizhou.',
      ...chapter(38, '三十八')
    },
    printCredit,
    print: liPrint,
    sprite: liIdle,
    battle: liBattle,
    bodyX: 32,
    headroom: 22
  },
  {
    ...art,
    rank: 36,
    tier: '天罡',
    name: '燕青',
    pinyin: 'Yàn Qīng',
    nameEn: 'Yan Qing',
    nickname: '浪子',
    nicknamePinyin: 'Làngzǐ',
    nicknameEn: 'Wanderer',
    star: { cn: '天巧星', pinyin: 'tiān qiǎo / xīng', en: 'the Skillful Star' },
    // The sprite is the bare-fisted boxer, Emily's choice (3 Dec 2026).
    weapon: { cn: '川弩', pinyin: 'chuān nǔ', en: 'a Sichuan crossbow' },
    background: { cn: '卢府心腹家仆', pinyin: 'Lú fǔ / xīn fù / jiā pú', en: 'trusted retainer of a wealthy Daming household' },
    story: {
      en: 'An orphan raised in a rich Daming household, Yan Qing grew up tattooed, quick-witted and musical, a deft wrestler and a dead shot with a small crossbow. When his master was framed and marched off to be murdered, Yan Qing shot the escorts, then ran to Liangshan for help.',
      cn: storyToCome
    },
    quote: {
      cn: '拿着一张川弩，只用三枝短箭，郊外落生，并不放空，箭到物落。',
      en: 'With a Sichuan crossbow and just three short bolts, he hunted the countryside and never missed: wherever a bolt flew, the game fell.',
      ...chapter(61, '六十一')
    },
    printCredit,
    print: yanPrint,
    sprite: yanIdle,
    battle: yanBattle,
    bodyX: 32,
    headroom: 19
  },
  {
    ...art,
    rank: 59,
    tier: '地煞',
    name: '扈三娘',
    pinyin: 'Hù Sānniáng',
    nameEn: 'Hu Sanniang',
    nickname: '一丈青',
    nicknamePinyin: 'Yīzhàngqīng',
    nicknameEn: 'One Zhang of Blue',
    star: { cn: '地慧星', pinyin: 'dì huì / xīng', en: 'the Bright Star' },
    weapon: { cn: '日月双刀', pinyin: 'rì yuè / shuāng dāo', en: 'a pair of sun-and-moon sabers' },
    background: { cn: '扈家庄扈太公之女', pinyin: 'Hù jiā zhuāng / Hù tài gōng / zhī / nǚ', en: 'daughter of Squire Hu of the Hu Family Village' },
    story: {
      en: 'The squire\'s daughter of the Hu Family Village, promised in marriage to a son of the hostile Zhu clan, she rode out with twin sabers when Liangshan attacked and dragged a boastful outlaw from his saddle. Captured, and with her village destroyed, she joined the band.',
      cn: storyToCome
    },
    quote: {
      cn: '惟有一个女儿最英雄，名唤一丈青扈三娘，使两口日月双刀，马上如法了得。',
      en: 'Only his daughter was the true hero: Hu Sanniang, One Zhang of Blue. She wields a pair of sun-and-moon sabers and is formidable on horseback.',
      ...chapter(47, '四十七')
    },
    printCredit,
    print: huPrint,
    sprite: huIdle,
    battle: huBattle,
    bodyX: 32,
    headroom: 22
  }
]

const current = ref(0)
// Bumped on every replay so the card remounts and the reveal runs again.
const run = ref(0)
const hero = computed(() => heroes[current.value])
const show = (i) => { current.value = i; run.value++ }
</script>

<template>
  <main class="lab">
    <h1>New hero reveal</h1>
    <p class="lab__note">
      Tap the lattice doors of the Hall of Subduing Demons: they burst open, the hero shimmers into view and plays their battle move, then the card's details fade in one by one. Tap the hero to see the move again, or tap the turn icon in the corner for the full print and their story.
      Pilot art; card text from the settled hero text. Chinese stories are still to come.
    </p>

    <div class="pick" role="group" aria-label="Hero">
      <button
        v-for="(h, i) in heroes"
        :key="h.nameEn"
        type="button"
        class="pick__btn"
        :aria-pressed="String(i === current)"
        @click="show(i)"
      >{{ h.nameEn }}</button>
    </div>

    <div class="slot">
      <HeroCard :key="`${current}-${run}`" :hero="hero" variant="full-art" reveal flippable />
    </div>

    <button type="button" class="replay" @click="run++">Replay the reveal</button>
  </main>
</template>

<style scoped>
.lab {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--s-4);
  max-width: var(--page-max);
  margin: 0 auto;
  padding: var(--s-8) var(--s-4) var(--s-16);
}
.lab h1 { margin: 0; }
.lab__note { margin: 0; max-width: 34rem; color: var(--c-muted); text-align: center; }
.pick { display: flex; flex-wrap: wrap; justify-content: center; gap: var(--s-2); }
.pick__btn,
.replay {
  font: inherit;
  font-weight: 600;
  padding: var(--s-2) var(--s-3);
  color: var(--c-ink);
  background: var(--c-panel);
  border: var(--bw-rule) solid var(--c-ink);
  cursor: pointer;
}
.pick__btn[aria-pressed='true'] { color: var(--c-on-button); background: var(--c-button); }
.pick__btn:focus-visible,
.replay:focus-visible { outline: 2px solid var(--c-red); outline-offset: 2px; }
.slot { width: 100%; max-width: 320px; }
</style>
