<script setup lang="ts">
import { computed } from "vue";
import type { ForecastPoint } from "~/composables/useCashflowApi";

const props = defineProps<{
  timeline: ForecastPoint[];
  minimumBuffer: number;
}>();

const width = 720;
const height = 260;
const padLeft = 64;
const padRight = 20;
const padY = 26;

const bounds = computed(() => {
  const vals = props.timeline.flatMap((p) => [p.base, p.optimistic, p.stress, props.minimumBuffer]);
  const min = Math.min(...vals, 0);
  const max = Math.max(...vals, 1000);
  return { min, max, span: Math.max(1, max - min) };
});

function toPolyline(selector: (p: ForecastPoint) => number): string {
  if (!props.timeline.length) return "";
  const { min, span } = bounds.value;
  return props.timeline
    .map((pt, i) => {
      const x = padLeft + (i / Math.max(1, props.timeline.length - 1)) * (width - padLeft - padRight);
      const y = height - padY - ((selector(pt) - min) / span) * (height - padY * 2);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
}

const baseLine = computed(() => toPolyline((p) => p.base));
const optLine = computed(() => toPolyline((p) => p.optimistic));
const stressLine = computed(() => toPolyline((p) => p.stress));
const bufferY = computed(() => {
  const { min, span } = bounds.value;
  return height - padY - ((props.minimumBuffer - min) / span) * (height - padY * 2);
});
const yTicks = computed(() => {
  const { min, max } = bounds.value;
  const mid = (min + max) / 2;
  return [
    { val: max, y: padY + 4 },
    { val: mid, y: height / 2 + 4 },
    { val: min, y: height - padY + 4 },
  ];
});
const xDates = computed(() => {
  const t = props.timeline;
  if (!t.length) return [];
  const midIdx = Math.floor((t.length - 1) / 2);
  return [
    { label: t[0].date, x: padLeft, anchor: "start" },
    { label: t[midIdx].date, x: (padLeft + width - padRight) / 2, anchor: "middle" },
    { label: t[t.length - 1].date, x: width - padRight, anchor: "end" },
  ];
});
</script>

<template>
  <div class="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h2 class="text-sm font-semibold text-slate-900">Liquidity Forecast Scenarios</h2>
      <div class="flex flex-wrap items-center gap-4 text-xs text-slate-600">
        <span class="inline-flex items-center gap-1"><span class="w-3 h-0.5 bg-emerald-500 inline-block" /> Optimistic</span>
        <span class="inline-flex items-center gap-1"><span class="w-3 h-0.5 bg-teal-700 inline-block" /> Base</span>
        <span class="inline-flex items-center gap-1"><span class="w-3 h-0.5 bg-rose-500 inline-block" /> Stress</span>
        <span class="inline-flex items-center gap-1"><span class="w-3 h-0.5 border-t border-dashed border-amber-600 inline-block" /> Buffer (${{ minimumBuffer.toLocaleString() }})</span>
      </div>
    </div>

    <div v-if="!timeline.length" class="py-10 text-center text-xs text-slate-500">No forecast timeline points available.</div>
    <svg v-else :viewBox="`0 0 ${width} ${height}`" role="img" aria-label="Cashflow forecast scenario chart" class="w-full h-64 bg-slate-50 rounded-lg border border-slate-100">
      <text v-for="tk in yTicks" :key="tk.y" :x="padLeft - 6" :y="tk.y" text-anchor="end" font-size="10" fill="#64748b">
        ${{ Math.round(tk.val).toLocaleString() }}
      </text>
      <text v-for="xd in xDates" :key="xd.label" :x="xd.x" :y="height - 6" :text-anchor="xd.anchor" font-size="10" fill="#64748b">
        {{ xd.label }}
      </text>
      <line :x1="padLeft" :x2="width - padRight" :y1="bufferY" :y2="bufferY" stroke="#d97706" stroke-width="1.5" stroke-dasharray="5 4" />
      <polyline fill="none" stroke="#10b981" stroke-width="2" :points="optLine" />
      <polyline fill="none" stroke="#0f766e" stroke-width="2.5" :points="baseLine" />
      <polyline fill="none" stroke="#f43f5e" stroke-width="2" :points="stressLine" />
    </svg>
  </div>
</template>
