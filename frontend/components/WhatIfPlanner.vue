<script setup lang="ts">
import { ref } from "vue";

const emit = defineEmits<{
  simulate: [payload: {
    horizon_days: number;
    receivable_delay_days: number;
    payable_deferral_days: number;
    revenue_growth_pct: number;
    extra_expense_monthly: number;
  }];
}>();

const receivableDelay = ref(0);
const payableDeferral = ref(0);
const revenueGrowth = ref(0);
const extraExpense = ref(0);

function applyWhatIf() {
  emit("simulate", {
    horizon_days: 60,
    receivable_delay_days: Number(receivableDelay.value),
    payable_deferral_days: Number(payableDeferral.value),
    revenue_growth_pct: Number(revenueGrowth.value),
    extra_expense_monthly: Number(extraExpense.value),
  });
}
</script>

<template>
  <form class="rounded-xl border border-slate-200 bg-white p-5 space-y-4" @submit.prevent="applyWhatIf">
    <div class="flex items-center justify-between">
      <h2 class="text-sm font-semibold text-slate-900">What-If Liquidity Planner</h2>
      <button type="submit" class="px-3.5 py-1.5 bg-teal-700 hover:bg-teal-800 text-white text-xs font-medium rounded-md">
        Run Simulation
      </button>
    </div>

    <div class="grid grid-cols-1 sm:grid-cols-4 gap-4 text-xs">
      <label class="space-y-1 block">
        <span class="text-slate-600 font-medium">AR Collection Delay (days): {{ receivableDelay }}d</span>
        <input v-model.number="receivableDelay" type="range" min="0" max="45" class="w-full" />
      </label>
      <label class="space-y-1 block">
        <span class="text-slate-600 font-medium">AP Payment Deferral (days): {{ payableDeferral }}d</span>
        <input v-model.number="payableDeferral" type="range" min="0" max="30" class="w-full" />
      </label>
      <label class="space-y-1 block">
        <span class="text-slate-600 font-medium">Revenue Growth (%): {{ revenueGrowth }}%</span>
        <input v-model.number="revenueGrowth" type="range" min="-30" max="40" class="w-full" />
      </label>
      <label class="space-y-1 block">
        <span class="text-slate-600 font-medium">Extra Monthly Spend ($)</span>
        <input v-model.number="extraExpense" type="number" min="0" step="500" class="w-full px-2.5 py-1 border border-slate-300 rounded num-tabular" />
      </label>
    </div>
  </form>
</template>
