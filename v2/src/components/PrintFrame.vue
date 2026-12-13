<script setup>
// Holds a woodblock print: a 4px ink frame with a faint halftone dot overlay,
// so artwork reads as printed on the same paper rather than pasted on top.
//
// The halftone is a CSS dot grid rather than an image, so it costs nothing and
// scales with the frame.
//
// `caption` is the source credit, shown as a figcaption under the frame. The
// default slot is drawn over the print, for things that sit in front of it.
defineProps({
  src: { type: String, default: '' },
  alt: { type: String, default: '' },
  ratio: { type: String, default: '4 / 5' }, // 'auto': the page's CSS sizes it
  caption: { type: String, default: '' }
})
</script>

<template>
  <figure class="print">
    <div class="print__frame" :style="ratio === 'auto' ? null : { aspectRatio: ratio }">
      <img v-if="src" class="print__img" :src="src" :alt="alt" />
      <div v-else class="print__placeholder" aria-hidden="true">
        <span class="brush">印</span>
      </div>
      <div class="print__halftone" aria-hidden="true"></div>
      <slot />
    </div>
    <figcaption v-if="caption" class="print__caption">{{ caption }}</figcaption>
  </figure>
</template>

<style scoped>
.print {
  margin: 0;
  min-width: 0;
}

.print__frame {
  position: relative;
  /* Heavy, square ink frame — the design frames every print this way (4px solid
   * ink, no radius). Rounding it makes the artwork read as a UI card rather than
   * something printed. */
  border: var(--bw-frame) solid var(--c-ink);
  border-radius: 0;
  background-color: var(--c-panel);
  overflow: hidden;
}

.print__caption {
  margin-top: var(--s-2);
  font-size: var(--t-sm);
  line-height: var(--lh-snug);
  color: var(--c-muted);
  overflow-wrap: anywhere;
}

.print__img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  /* Shown in full colour, unfiltered: these are colour woodblocks and the
   * colour is the thing worth showing. */
}

.print__placeholder {
  display: grid;
  place-items: center;
  width: 100%;
  height: 100%;
  background-color: var(--c-ground);
  color: var(--c-rule);
  font-size: var(--t-3xl);
}

.print__halftone {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background-image: radial-gradient(circle, color-mix(in srgb, var(--c-ink) 12%, transparent) 0.9px, transparent 1px);
  background-size: 4px 4px;
  mix-blend-mode: multiply;
}
</style>
