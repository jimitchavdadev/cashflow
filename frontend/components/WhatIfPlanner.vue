<script setup lang="ts">
import { ref } from "vue";
import type { SavedScenarioItem } from "~/composables/useCashflowApi";

defineProps<{
  scenarios: SavedScenarioItem[];
  canEdit: boolean;
  busy?: boolean;
}>();

const emit = defineEmits<{
  simulate: [payload: {
    horizon_days: number;
    receivable_delay_days: number;
    payable_deferral_days: number;
    revenue_growth_pct: number;
    extra_expense_monthly: number;
    scenario_name?: string;
  }];
  deleteScenario: [id: string];
}>();

const receivableDelay = ref(0);
const payableDeferral = ref(0);
const revenueGrowth = ref(0);
const extraExpense = ref(0);
const scenarioName = ref("");

function applyWhatIf() {
  const name = scenarioName.value.trim();
  emit("simulate", {
    horizon_days: 60,
    receivable_delay_days: Number(receivableDelay.value),
    payable_deferral_days: Number(payableDeferral.value),
    revenue_growth_pct: Number(revenueGrowth.value),
    extra_expense_monthly: Number(extraExpense.value),
    ...(name ? { scenario_name: name } : {}),
  });
  if (name) scenarioName.value = "";
}

function loadScenario(sc: SavedScenarioItem) {
  receivableDelay.value = sc.receivable_delay_days;
  payableDeferral.value = sc.payable_deferral_days;
  revenueGrowth.value = sc.revenue_growth_pct;
  extraExpense.value = sc.extra_expense_monthly;
  emit("simulate", {
    horizon_days: sc.horizon_days,
    receivable_delay_days: sc.receivable_delay_days,
    payable_deferral_days: sc.payable_deferral_days,
    revenue_growth_pct: sc.revenue_growth_pct,
    extra_expense_monthly: sc.extra_expense_monthly,
  });
}
</script>

<template>
  <form class="rounded-xl border border-slate-200 bg-white p-5 space-y-4" @submit.prevent="applyWhatIf">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h2 class="text-sm font-semibold text-slate-900">What-If Liquidity Planner</h2>
      <div class="flex flex-wrap items-center gap-2 w-full sm:w-auto">
        <input v-if="canEdit" v-model="scenarioName" maxlength="120" placeholder="Optional scenario name" aria-label="Scenario name" class="flex-1 min-w-0 px-2.5 py-1.5 text-xs border border-slate-300 rounded-md" />
        <button type="submit" :disabled="busy" class="px-3.5 py-1.5 bg-teal-700 hover:bg-teal-800 disabled:opacity-50 text-white text-xs font-medium rounded-md">
          {{ busy ? "Running..." : "Run Simulation" }}
        </button>
      </div>
    </div>

    <div class="grid grid-cols-1 sm:grid-cols-4 gap-4 text-xs">
      <label class="space-y-1 block">
        <span class="text-slate-600 font-medium">AR Collection Delay (days): {{ receivableDelay }}d</span>
        <input v-model.number="receivableDelay" type="range" min="0" max="60" class="w-full" />
      </label>
      <label class="space-y-1 block">
        <span class="text-slate-600 font-medium">AP Payment Deferral (days): {{ payableDeferral }}d</span>
        <input v-model.number="payableDeferral" type="range" min="0" max="60" class="w-full" />
      </label>
      <label class="space-y-1 block">
        <span class="text-slate-600 font-medium">Revenue Growth (%): {{ revenueGrowth }}%</span>
        <input v-model.number="revenueGrowth" type="range" min="-50" max="100" class="w-full" />
      </label>
      <label class="space-y-1 block">
        <span class="text-slate-600 font-medium">Extra Monthly Spend ($)</span>
        <input v-model.number="extraExpense" type="number" min="0" max="500000" step="500" class="w-full px-2.5 py-1 border border-slate-300 rounded num-tabular" />
      </label>
    </div>

    <div v-if="scenarios.length" class="pt-2 border-t border-slate-100 flex flex-wrap items-center gap-2 text-xs">
      <span class="text-slate-500">Saved scenarios:</span>
      <div v-for="sc in scenarios" :key="sc.id" class="inline-flex items-center gap-1 px-2 py-1 rounded bg-slate-100 text-slate-700">
        <button type="button" class="hover:underline font-medium" @click="loadScenario(sc)">{{ sc.name }}</button>
        <button v-if="canEdit" type="button" aria-label="Delete scenario" class="text-rose-600 hover:text-rose-800 ml-1" @click="emit('deleteScenario', sc.id)">×</button>
      </div>
    </div>
  </form>
</template>
