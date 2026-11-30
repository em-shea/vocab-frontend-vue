<script setup>
import { computed, ref } from 'vue'
import HeroCard from '../components/HeroCard.vue'
import huPrint from '../assets/prints/heroes/hu-sanniang.jpg'
import luPrint from '../assets/prints/heroes/lu-zhishen.jpg'
import wuPrint from '../assets/prints/heroes/wu-song.jpg'
import liPrint from '../assets/prints/heroes/li-kui.jpg'
import huIdle from '../assets/sprites/hu-sanniang-idle-card.png'
import luIdle from '../assets/sprites/lu-zhishen-idle-card.png'
import wuIdle from '../assets/sprites/wu-song-idle-card.png'
import liIdle from '../assets/sprites/li-kui-idle-card.png'
import huBattle from '../assets/sprites/hu-sanniang-battle.png'
import luBattle from '../assets/sprites/lu-zhishen-battle.png'
import wuBattle from '../assets/sprites/wu-song-battle.png'
import liBattle from '../assets/sprites/li-kui-battle.png'

// Internal preview: the "new hero revealed" moment on the full-art card, with
// the four pilot heroes' real sprites, battle moves and prints. Headings here
// are hard-coded English. Art comes from tools/sprites/export_card.py, which
// also printed the placement fields below. Facts and stories were checked
// against the novel (120-chapter edition) on 30 Nov 2026; the stories name no
// other hero, since the player may not have collected them yet.

// Shared by every pilot: the idle is 10 frames at 80 ms, the battle 17 at 70 ms,
// and the feet stand on row 61 of the 64px frame.
const art = { frames: 10, frameMs: 80, battleFrames: 17, battleMs: 70, feetRow: 61 }
const printCredit = {
  en: 'Utagawa Kuniyoshi, One Hundred and Eight Heroes of the Popular Water Margin, c. 1827–1830. Public domain.',
  cn: '歌川国芳，《通俗水浒传豪杰百八人之一个》，约 1827–1830 年。公有领域。'
}

const heroes = [
  {
    ...art,
    rank: 13,
    tier: '天罡',
    name: '鲁智深',
    pinyin: 'Lǔ Zhìshēn',
    nameEn: 'Lu Zhishen',
    nickname: '花和尚',
    nicknamePinyin: 'huā héshang',
    nicknameEn: 'Tattooed Monk',
    star: { cn: '天孤星', pinyin: 'tiān gū / xīng', en: 'the Solitary Star' },
    weapon: { cn: '水磨禅杖', pinyin: 'shuǐ mó / chán zhàng', en: 'polished monk\'s staff' },
    background: { cn: '经略府提辖', pinyin: 'jīng lüè fǔ / tí xiá', en: 'Garrison major under the Weizhou commissioner' },
    story: {
      en: 'As a garrison major, he killed a local bully with three punches to save a wronged ballad singer, then fled and became a monk on Mount Wutai. Too fond of wine and brawling for monastery life, he was sent to a temple in the capital, rescued a framed friend from hired killers in Wild Boar Forest, and ended up an outlaw at Liangshan.',
      cn: '鲁达做提辖时，为救受欺的卖唱女，三拳打死了当地恶霸，逃到五台山出家，法号智深。他酗酒闹寺，被遣往东京大相国寺，后在野猪林救下遭人陷害的好友，终上梁山。'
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
    nicknamePinyin: 'xíngzhě',
    nicknameEn: 'The Pilgrim',
    star: { cn: '天伤星', pinyin: 'tiān shāng / xīng', en: 'the Wounded Star' },
    weapon: { cn: '哨棒', pinyin: 'shào bàng', en: 'cudgel' },
    background: { cn: '阳谷县都头', pinyin: 'Yáng gǔ xiàn / dū tóu', en: 'Constable of Yanggu County' },
    story: {
      en: 'When his staff snapped, he beat a man-eating tiger to death on Jingyang Ridge with his fists, and was made constable of Yanggu. When he learned his elder brother had been poisoned by his sister-in-law and her lover, he avenged him and was exiled. Framed again, and hunted after a night of bloody revenge, he disguised himself as a wandering pilgrim, joined an outlaw band in the mountains, and later came to Liangshan.',
      cn: '武松在景阳冈哨棒打断，便挥拳打死猛虎，当上阳谷县都头。得知哥哥被嫂嫂和她的情夫毒死，他为兄报仇，被发配充军。后来他再遭陷害，血溅鸳鸯楼，扮作行者躲避追捕，先在二龙山落草，后归梁山。'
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
    nicknamePinyin: 'hēi xuànfēng',
    nicknameEn: 'Black Whirlwind',
    star: { cn: '天杀星', pinyin: 'tiān shā / xīng', en: 'the Killing Star' },
    weapon: { cn: '双板斧', pinyin: 'shuāng / bǎn fǔ', en: 'twin broad axes' },
    background: { cn: '江州小牢子', pinyin: 'Jiāng zhōu / xiǎo / láo zi', en: 'Jailer in Jiangzhou' },
    story: {
      en: 'A jailer in Jiangzhou with a fiery temper, fiercely loyal to the man he called elder brother. When that man was led out to be executed, he leapt from a teahouse roof with his twin axes and cut a path through the execution ground. Bringing his mother to Liangshan, he lost her to tigers on Yiling Ridge, and killed all four in revenge.',
      cn: '李逵在江州当小牢子，性如烈火，对结义的哥哥忠心耿耿。哥哥被押上法场，他抡起双斧从茶坊楼上跳下，杀出一条血路。他回乡接老母上山，母亲在沂岭被老虎吃掉，他一怒杀了四虎。'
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
    rank: 59,
    tier: '地煞',
    name: '扈三娘',
    pinyin: 'Hù Sānniáng',
    nameEn: 'Hu Sanniang',
    nickname: '一丈青',
    nicknamePinyin: 'yīzhàngqīng',
    nicknameEn: 'Ten Feet of Blue',
    star: { cn: '地慧星', pinyin: 'dì huì / xīng', en: 'the Wise Star' },
    weapon: { cn: '日月双刀', pinyin: 'rì yuè / shuāng dāo', en: 'twin sabres' },
    background: { cn: '扈家庄庄主之女', pinyin: 'Hù jiā zhuāng / zhuāng zhǔ / zhī / nǚ', en: 'Daughter of the lord of Hu Family Manor' },
    story: {
      en: 'The finest fighter of the Hu Family Manor, she rode into battle with twin sabres and a red silk lasso. When Liangshan attacked the neighbouring Zhu Family Village, she captured one of its captains in single combat and held off two more, until a former imperial arms instructor finally took her. With her family\'s manor destroyed, she joined Liangshan, fought its battles on horseback, and later lassoed an imperial general off his horse.',
      cn: '扈三娘是扈家庄武艺最高强的人，惯使日月双刀和红锦套索。梁山攻打相邻的祝家庄时，她阵前活捉了一名梁山头领，又力敌两人，直到被曾任禁军教头的好汉擒住。扈家庄被毁后，她加入梁山，在马上南征北战，后来又在阵前用套索活捉了一员朝廷大将。'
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
      Pilot art; facts and stories checked against the novel.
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
