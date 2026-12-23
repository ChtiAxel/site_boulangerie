<script setup lang="ts">
import { SHOP } from '@/lib/shop'

const label = `Plan dessiné du quartier, sans échelle : la boutique ${SHOP.name} est marquée d’un repère doré ${SHOP.street.replace('Rue', 'rue')}, entre le mail et le quai du canal, près de l’écluse.`

const streets = [
  'M0 276 C 200 286, 420 316, 640 336', // the quay
  'M0 362 C 200 372, 420 402, 640 422', // the far quay
  'M0 122 C 160 112, 420 132, 640 102',
  'M0 212 C 180 207, 420 227, 640 217',
  'M90 0 C 95 100, 100 200, 104 282',
  'M520 0 C 515 110, 510 220, 506 326',
  'M200 0 C 240 110, 300 220, 372 318', // the shop's street, down to the lock
]

// Trees along the mail, a tree-lined promenade.
// Kept clear of the street they straddle.
const trees = [416, 442, 468, 494, 546, 572, 598].map((x) => ({
  x,
  y: 86 - (x - 416) * 0.13,
}))
</script>

<template>
  <svg
    class="quarter-map"
    viewBox="0 0 640 440"
    role="img"
    :aria-label="label"
    xmlns="http://www.w3.org/2000/svg"
  >
    <rect class="ground" width="640" height="440" />

    <!-- Canal, with its quays on both banks and a lock. -->
    <path
      class="water"
      d="M0 288 C 200 298, 420 328, 640 348 L 640 400 C 420 380, 200 350, 0 340 Z"
    />
    <g class="ripples">
      <path d="M240 330 q 12 -6 24 0 t 24 0" />
      <path d="M170 330 q 12 -6 24 0 t 24 0" />
      <path d="M515 366 q 12 -6 24 0 t 24 0" />
      <path d="M585 374 q 12 -6 24 0 t 24 0" />
    </g>
    <g class="lock">
      <line x1="366" y1="321" x2="366" y2="372" />
      <line x1="388" y1="324" x2="388" y2="375" />
    </g>

    <!-- Streets: a wide gold stroke under a narrower ground one leaves two gold edges. -->
    <g v-for="layer in ['edge', 'core']" :key="layer" class="streets" :class="layer">
      <path v-for="d in streets" :key="d" :d="d" />
    </g>

    <!-- The mail: a row of trees. -->
    <g class="trees">
      <circle v-for="(t, i) in trees" :key="i" :cx="t.x" :cy="t.y" r="7" />
    </g>

    <g class="labels">
      <text x="500" y="58" text-anchor="end">le mail</text>
      <text class="water-label" x="70" y="336" transform="rotate(3 70 336)">
        le canal
      </text>
      <text x="124" y="262" transform="rotate(3 124 262)">le quai</text>
      <text class="water-label small" x="398" y="356" transform="rotate(6 398 356)">
        l’écluse
      </text>
    </g>

    <!-- North arrow. -->
    <g class="compass" transform="translate(600 160)">
      <path d="M0 -22 L 7 6 L 0 1 L -7 6 Z" />
      <text y="26" text-anchor="middle">N</text>
    </g>

    <!-- The shop. -->
    <g class="shop">
      <line class="leader" x1="282" y1="168" x2="296" y2="167" />
      <circle class="halo" cx="274" cy="170" r="15" />
      <circle class="pin" cx="274" cy="170" r="8" />
      <rect class="plate" x="296" y="138" width="240" height="58" />
      <rect class="plate-rule" x="300" y="142" width="232" height="50" />
      <text class="plate-name" x="416" y="166" text-anchor="middle">{{ SHOP.name }}</text>
      <text class="plate-street" x="398" y="184" text-anchor="middle">
        {{ SHOP.street }}
      </text>
    </g>

    <rect class="frame" x="6" y="6" width="628" height="428" />
    <rect class="frame inner" x="12" y="12" width="616" height="416" />
  </svg>
</template>

<style scoped>
.quarter-map {
  display: block;
  width: 100%;
  height: auto;
}
.ground {
  fill: var(--green);
}
.water {
  fill: #0d241c;
}
.ripples path {
  fill: none;
  stroke: var(--gold);
  stroke-width: 1.2;
  opacity: 0.55;
}
.lock line {
  stroke: var(--gold);
  stroke-width: 3;
}
.streets path {
  fill: none;
  stroke-linecap: butt;
  stroke-linejoin: round;
}
.edge path {
  stroke: var(--gold);
  stroke-width: 15;
}
.core path {
  stroke: var(--green);
  stroke-width: 12;
}
.trees circle {
  fill: none;
  stroke: var(--gold);
  stroke-width: 1.5;
}
.labels text {
  fill: var(--cream);
  font-family: var(--font-text);
  font-size: 19px;
  font-weight: 600;
  font-variant-caps: all-small-caps;
  letter-spacing: 0.14em;
}
.labels .water-label {
  fill: var(--gold);
  font-family: var(--font-display);
  font-variant-caps: normal;
  font-weight: 400;
  font-size: 22px;
  letter-spacing: 0.04em;
}
.labels .water-label.small {
  font-size: 18px;
}
.compass path {
  fill: var(--gold);
}
.compass text {
  fill: var(--gold);
  font-family: var(--font-display);
  font-size: 16px;
}
.halo {
  fill: none;
  stroke: var(--gold);
  stroke-width: 1.5;
}
.pin {
  fill: var(--gold);
  stroke: var(--cream);
  stroke-width: 2;
}
.leader {
  stroke: var(--gold);
  stroke-width: 1.5;
}
.plate {
  fill: var(--cream);
  stroke: var(--gold);
  stroke-width: 1.5;
}
.plate-rule {
  fill: none;
  stroke: var(--green);
  stroke-width: 0.8;
  opacity: 0.5;
}
.plate-name {
  fill: var(--green);
  font-family: var(--font-display);
  font-size: 19px;
}
.plate-street {
  fill: var(--green);
  font-family: var(--font-text);
  font-size: 15px;
  font-weight: 600;
  font-variant-caps: all-small-caps;
  letter-spacing: 0.12em;
}
.frame {
  fill: none;
  stroke: var(--gold);
  stroke-width: 1.5;
}
.frame.inner {
  stroke-width: 0.8;
  opacity: 0.6;
}
/* Small screens: larger lettering so the plan stays legible once scaled down. */
@media (max-width: 40rem) {
  .labels text {
    font-size: 28px;
  }
  .labels .water-label {
    font-size: 30px;
  }
  .labels .water-label.small {
    font-size: 24px;
  }
  .ripples,
  .compass {
    display: none;
  }
  .shop {
    transform: scale(1.35);
    transform-box: view-box;
    transform-origin: 274px 170px;
  }
}
</style>
