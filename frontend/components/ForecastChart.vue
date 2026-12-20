<script setup lang="ts">
import { computed } from "vue";
import type { ForecastPoint } from "~/composables/useCashflowApi";

const props = defineProps<{
  timeline: ForecastPoint[];
  minimumBuffer: number;
}>();

const width = 680;
const height = 250;
const pad = 28;

const bounds = computed(() => {
  const vals = props.timeline.flatMap((p) => [p.base, p.optimistic, p.stress, props.minimumBuffer]);
  const min = Math.min(...vals, 0);
  const max = Math.max(...vals, 1000);
  return { min, span: Math.max(1, max - min) };
});

function toPolyline(selector: (p: ForecastPoint) => number): string {
  if (!props.timeline.length) return "";
  const { min, span } = bounds.value;
  return props.timeline
    .map((pt, i) => {
      const x = pad + (i / Math.max(1, props.timeline.length - 1)) * (width - pad * 2);
      const y = height - pad - ((selector(pt) - min) / span) * (height - pad * 2);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
}

const baseLine = computed(() => toPolyline((p) => p.base));
const optLine = computed(() => toPolyline((p) => p.optimistic));
const stressLine = computed(() => toPolyline((p) => p.stress));
const bufferY = computed(() => {
  const { min, span } = bounds.value;
  return height - pad - ((props.minimumBuffer - min) / span) * (height - pad * 2);
});
</script>

<template>
  <div class="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h2 class="text-sm font-semibold text-slate-900">Liquidity Forecast Scenarios</h2>
      <div class="flex items-center gap-4 text-xs text-slate-600">
        <span class="inline-flex items-center gap-1"><span class="w-3 h-0.5 bg-emerald-500 inline-block" /> Optimistic</span>
        <span class="inline-flex items-center gap-1"><span class="w-3 h-0.5 bg-teal-700 inline-block" /> Base</span>
        <span class="inline-flex items-center gap-1"><span class="w-3 h-0.5 bg-rose-500 inline-block" /> Stress</span>
        <span class="inline-flex items-center gap-1"><span class="w-3 h-0.5 border-t border-dashed border-amber-600 inline-block" /> Buffer (${{ minimumBuffer.toLocaleString() }})</span>
      </div>
    </div>

    <svg :viewBox="`0 0 ${width} ${height}`" role="img" aria-label="Cashflow forecast scenario chart" class="w-full h-60 bg-slate-50 rounded-lg border border-slate-100">
      <line :x1="pad" :x2="width - pad" :y1="bufferY" :y2="bufferY" stroke="#d97706" stroke-width="1.5" stroke-dasharray="5 4" />
      <polyline fill="none" stroke="#10b981" stroke-width="2" :points="optLine" />
      <polyline fill="none" stroke="#0f766e" stroke-width="2.5" :points="baseLine" />
      <polyline fill="none" stroke="#f43f5e" stroke-width="2" :points="stressLine" />
    </svg>
  </div>
</template>
