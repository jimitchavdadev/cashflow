<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useCashflowApi, type CashUser, type ForecastResponse, type InvoiceItem, type OverviewResponse, type SavedScenarioItem, type TransactionItem } from "~/composables/useCashflowApi";

const { getToken, setToken, clearToken, request } = useCashflowApi();
const user = ref<CashUser | null>(null);
const email = ref("finance@cashflow.demo");
const password = ref("DemoPass123!");
const authError = ref("");
const authLoading = ref(false);
const loadError = ref("");
const simBusy = ref(false);

const overview = ref<OverviewResponse | null>(null);
const forecast = ref<ForecastResponse | null>(null);
const invoices = ref<InvoiceItem[]>([]);
const transactions = ref<TransactionItem[]>([]);
const scenarios = ref<SavedScenarioItem[]>([]);
const canEdit = computed(() => user.value?.role !== "VIEWER");

async function loadAll(simParams?: Record<string, number | string>) {
  loadError.value = "";
  simBusy.value = Boolean(simParams);
  try {
    const fc = await request<ForecastResponse>("/forecast/simulate", {
      method: "POST",
      body: JSON.stringify(simParams || { horizon_days: 60 }),
    });
    if (!getToken()) return;
    const [ov, inv, txs, sc] = await Promise.all([
      request<OverviewResponse>("/overview"),
      request<InvoiceItem[]>("/invoices"),
      request<TransactionItem[]>("/transactions"),
      request<SavedScenarioItem[]>("/scenarios"),
    ]);
    overview.value = ov;
    invoices.value = inv;
    forecast.value = fc;
    transactions.value = txs;
    scenarios.value = sc;
  } catch (e) {
    loadError.value = e instanceof Error ? e.message : "Failed to load dashboard data";
  } finally {
    simBusy.value = false;
  }
}

async function deleteScenario(id: string) {
  try {
    await request(`/scenarios/${id}`, { method: "DELETE" });
    scenarios.value = scenarios.value.filter((s) => s.id !== id);
  } catch (e) {
    loadError.value = e instanceof Error ? e.message : "Failed to delete scenario";
  }
}

async function login(demoEmail?: string) {
  if (authLoading.value) return;
  authError.value = "";
  authLoading.value = true;
  try {
    const res = await request<{ access_token: string; user: CashUser }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email: demoEmail || email.value, password: password.value }),
    });
    setToken(res.access_token);
    user.value = res.user;
    await loadAll();
  } catch (e) {
    authError.value = e instanceof Error ? e.message : "Authentication failed";
  } finally {
    authLoading.value = false;
  }
}

function logout() {
  clearToken();
  user.value = null;
  overview.value = null;
  forecast.value = null;
  invoices.value = [];
  transactions.value = [];
  scenarios.value = [];
  authError.value = "";
  loadError.value = "";
}

onMounted(async () => {
  if (!getToken()) return;
  try {
    user.value = await request<CashUser>("/auth/me");
    await loadAll();
  } catch {
    logout();
  }
});
</script>

<template>
  <div class="min-h-screen bg-slate-50 text-slate-900">
    <div v-if="!user" class="min-h-screen flex items-center justify-center px-4">
      <div class="w-full max-w-md bg-white border border-slate-200 rounded-xl p-7 shadow-sm space-y-5">
        <div>
          <h1 class="text-xl font-semibold text-slate-900">CashFlow</h1>
          <p class="text-xs text-slate-500">Business Liquidity Intelligence & Shortfall Forecasting</p>
        </div>
        <div v-if="authError" role="alert" class="text-xs text-rose-700 bg-rose-50 p-2.5 rounded">{{ authError }}</div>
        <form class="space-y-3" @submit.prevent="login()">
          <input v-model="email" type="email" required aria-label="Email" class="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
          <input v-model="password" type="password" required aria-label="Password" class="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
          <button type="submit" :disabled="authLoading" class="w-full py-2.5 bg-teal-700 hover:bg-teal-800 disabled:opacity-50 text-white text-sm font-medium rounded-md">
            {{ authLoading ? "Signing In..." : "Sign In" }}
          </button>
        </form>
        <div class="pt-3 border-t border-slate-200 grid grid-cols-3 gap-2">
          <button v-for="e in ['owner@cashflow.demo', 'finance@cashflow.demo', 'viewer@cashflow.demo']" :key="e" type="button" :disabled="authLoading" class="px-2 py-1.5 text-[11px] border border-slate-300 rounded hover:bg-slate-50 disabled:opacity-50" @click="login(e)">
            {{ e.split('@')[0].toUpperCase() }}
          </button>
        </div>
      </div>
    </div>

    <div v-else>
      <header class="bg-white border-b border-slate-200 px-6 py-4 flex flex-wrap items-center justify-between gap-3">
        <div class="flex items-center gap-3">
          <span class="font-semibold text-lg">CashFlow</span>
          <span v-if="overview?.is_demo" class="text-xs px-2 py-0.5 rounded bg-amber-50 border border-amber-200 text-amber-800">Demo Business Dataset Active</span>
        </div>
        <div class="flex items-center gap-3 text-xs">
          <span>{{ user.email }} ({{ user.role }})</span>
          <button type="button" class="px-3 py-1.5 border border-slate-300 rounded hover:bg-slate-50" @click="logout">Sign Out</button>
        </div>
      </header>

      <main class="max-w-7xl mx-auto p-6 space-y-6">
        <div v-if="loadError" role="alert" class="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800">{{ loadError }}</div>

        <div v-if="overview" class="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div class="bg-white border border-slate-200 rounded-xl p-4">
            <div class="text-xs uppercase text-slate-500">Cash Position</div>
            <div class="text-2xl font-semibold mt-1 num-tabular">${{ overview.total_cash.toLocaleString() }}</div>
          </div>
          <div class="bg-white border border-slate-200 rounded-xl p-4">
            <div class="text-xs uppercase text-slate-500">Receivables (AR)</div>
            <div class="text-2xl font-semibold mt-1 text-emerald-700 num-tabular">${{ overview.ar_pending.toLocaleString() }}</div>
          </div>
          <div class="bg-white border border-slate-200 rounded-xl p-4">
            <div class="text-xs uppercase text-slate-500">Payables (AP)</div>
            <div class="text-2xl font-semibold mt-1 text-rose-700 num-tabular">${{ overview.ap_pending.toLocaleString() }}</div>
          </div>
          <div class="bg-white border border-slate-200 rounded-xl p-4">
            <div class="text-xs uppercase text-slate-500">Projected Runway</div>
            <div class="text-2xl font-semibold mt-1 num-tabular">{{ overview.runway_days }} days</div>
          </div>
        </div>

        <div v-if="overview?.accounts.length" class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div v-for="acc in overview.accounts" :key="acc.id" class="bg-white border border-slate-200 rounded-lg px-4 py-2.5 flex items-center justify-between text-xs">
            <div><span class="font-medium text-slate-900">{{ acc.name }}</span> <span class="text-slate-500">· {{ acc.institution }}</span></div>
            <span class="font-semibold num-tabular">${{ acc.current_balance.toLocaleString() }}</span>
          </div>
        </div>

        <div v-if="forecast?.first_shortfall" role="alert" class="p-4 rounded-xl bg-rose-50 border border-rose-200 text-sm text-rose-900">
          <strong>Cash Shortfall Warning:</strong> Base forecast drops to
          <span class="font-semibold num-tabular">${{ forecast.first_shortfall.projected_balance.toLocaleString() }}</span>
          on <strong>{{ forecast.first_shortfall.date }}</strong> (deficit ${{ forecast.first_shortfall.deficit.toLocaleString() }} below buffer).
        </div>

        <div v-if="overview?.late_payment_alerts.length" class="p-4 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">
          <strong>Late-Payment Alerts:</strong>
          <span v-for="a in overview.late_payment_alerts" :key="a.invoice_id" class="ml-2">
            {{ a.counterparty }} (${{ a.amount.toLocaleString() }}, {{ a.days_overdue }}d overdue)
          </span>
        </div>

        <WhatIfPlanner :scenarios="scenarios" :can-edit="canEdit" :busy="simBusy" @simulate="loadAll" @delete-scenario="deleteScenario" />
        <ForecastChart v-if="forecast" :timeline="forecast.timeline" :minimum-buffer="forecast.minimum_buffer" />

        <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div class="lg:col-span-8 space-y-6 min-w-0">
            <InvoiceQueue :invoices="invoices" :can-edit="canEdit" @refreshed="loadAll()" />
            <TransactionLedger :transactions="transactions" :accounts="overview?.accounts || []" :can-edit="canEdit" @refreshed="loadAll()" />
          </div>
          <div v-if="overview" class="lg:col-span-4 rounded-xl border border-slate-200 bg-white p-5 space-y-3 h-fit min-w-0">
            <h2 class="text-sm font-semibold text-slate-900">Expense Categorisation</h2>
            <div v-if="!overview.expense_breakdown.length" class="py-4 text-center text-xs text-slate-500">No expenses categorized yet.</div>
            <div v-else v-for="cat in overview.expense_breakdown" :key="cat.category" class="flex justify-between text-xs py-1.5 border-b border-slate-100">
              <span class="font-mono text-slate-700">{{ cat.category }}</span>
              <span class="font-semibold num-tabular">${{ cat.total.toLocaleString() }}</span>
            </div>
          </div>
        </div>
      </main>
    </div>
  </div>
</template>
