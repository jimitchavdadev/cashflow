<script setup lang="ts">
import { ref } from "vue";
import { useCashflowApi, type InvoiceItem } from "~/composables/useCashflowApi";

const props = defineProps<{
  invoices: InvoiceItem[];
  canEdit: boolean;
}>();

const emit = defineEmits<{ refreshed: [] }>();
const { request } = useCashflowApi();

const direction = ref<"RECEIVABLE" | "PAYABLE">("PAYABLE");
const counterparty = ref("");
const amount = ref("1200");
const dueDate = ref(new Date(Date.now() + 7 * 86400_000).toISOString().slice(0, 10));
const error = ref("");

async function addInvoice() {
  error.value = "";
  try {
    await request("/invoices", {
      method: "POST",
      body: JSON.stringify({
        direction: direction.value,
        counterparty: counterparty.value,
        amount: Number.parseFloat(amount.value),
        due_date: dueDate.value,
      }),
    });
    counterparty.value = "";
    emit("refreshed");
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to save invoice";
  }
}

async function markPaid(id: string) {
  await request(`/invoices/${id}/mark-paid`, { method: "POST" });
  emit("refreshed");
}
</script>

<template>
  <div class="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
    <h2 class="text-sm font-semibold text-slate-900">Receivables & Payables Schedule</h2>

    <form v-if="canEdit" class="grid grid-cols-1 sm:grid-cols-5 gap-2" @submit.prevent="addInvoice">
      <select v-model="direction" aria-label="Invoice direction" class="px-2.5 py-1.5 text-xs border border-slate-300 rounded">
        <option value="RECEIVABLE">Receivable (AR)</option>
        <option value="PAYABLE">Payable (AP)</option>
      </select>
      <input v-model="counterparty" required placeholder="Counterparty" aria-label="Counterparty" class="px-2.5 py-1.5 text-xs border border-slate-300 rounded sm:col-span-2" />
      <input v-model="amount" type="number" step="0.01" required aria-label="Invoice amount" class="px-2.5 py-1.5 text-xs border border-slate-300 rounded num-tabular" />
      <div class="flex gap-1.5">
        <input v-model="dueDate" type="date" required aria-label="Due date" class="w-full px-2 py-1.5 text-xs border border-slate-300 rounded" />
        <button type="submit" class="px-3 py-1.5 bg-teal-700 text-white text-xs font-medium rounded shrink-0">Add</button>
      </div>
    </form>
    <div v-if="error" role="alert" class="text-xs text-rose-600">{{ error }}</div>

    <div class="divide-y divide-slate-100 text-xs">
      <div v-for="inv in invoices" :key="inv.id" class="py-2.5 flex flex-wrap items-center justify-between gap-2">
        <div>
          <span class="font-medium text-slate-900">{{ inv.counterparty }}</span>
          <span class="ml-2 px-1.5 py-0.5 rounded text-[11px]" :class="inv.direction === 'RECEIVABLE' ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'">
            {{ inv.direction }}
          </span>
          <span class="ml-2 text-slate-500">Due {{ inv.due_date }} · {{ inv.category }}</span>
        </div>
        <div class="flex items-center gap-3">
          <span class="font-semibold num-tabular">${{ inv.amount.toLocaleString() }}</span>
          <span class="px-2 py-0.5 rounded bg-slate-100 text-slate-700">{{ inv.status }}</span>
          <button
            v-if="canEdit && inv.status !== 'PAID'"
            type="button"
            class="px-2.5 py-1 bg-slate-900 text-white rounded hover:bg-slate-800"
            @click="markPaid(inv.id)"
          >
            Settle
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
