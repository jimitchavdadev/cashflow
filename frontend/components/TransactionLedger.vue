<script setup lang="ts">
import { ref } from "vue";
import { useCashflowApi, type BankAccountItem, type TransactionItem } from "~/composables/useCashflowApi";

const props = defineProps<{
  transactions: TransactionItem[];
  accounts: BankAccountItem[];
  canEdit: boolean;
}>();

const emit = defineEmits<{ refreshed: [] }>();
const { request } = useCashflowApi();

const txDate = ref(new Date().toISOString().slice(0, 10));
const description = ref("");
const amount = ref("500");
const bankAccountId = ref("");
const error = ref("");
const submitting = ref(false);

async function addTransaction() {
  if (submitting.value) return;
  error.value = "";
  const parsed = Number.parseFloat(amount.value);
  if (!Number.isFinite(parsed) || parsed === 0) {
    error.value = "Amount must be a non-zero number";
    return;
  }
  submitting.value = true;
  try {
    await request("/transactions", {
      method: "POST",
      body: JSON.stringify({
        tx_date: txDate.value,
        description: description.value,
        amount: parsed,
        ...(bankAccountId.value ? { bank_account_id: bankAccountId.value } : {}),
      }),
    });
    description.value = "";
    emit("refreshed");
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to record transaction";
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <div class="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
    <h2 class="text-sm font-semibold text-slate-900">Recent Cash Transactions</h2>

    <form v-if="canEdit" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-2" @submit.prevent="addTransaction">
      <input v-model="txDate" type="date" required aria-label="Transaction date" class="w-full min-w-0 px-2 py-1.5 text-xs border border-slate-300 rounded" />
      <input v-model="description" required minlength="2" placeholder="Description" aria-label="Transaction description" class="w-full min-w-0 px-2.5 py-1.5 text-xs border border-slate-300 rounded lg:col-span-2" />
      <input v-model="amount" type="number" step="0.01" required aria-label="Transaction amount" class="w-full min-w-0 px-2.5 py-1.5 text-xs border border-slate-300 rounded num-tabular" />
      <select v-model="bankAccountId" aria-label="Bank account" class="w-full min-w-0 px-2 py-1.5 text-xs border border-slate-300 rounded">
        <option value="">Default Account</option>
        <option v-for="a in props.accounts" :key="a.id" :value="a.id">{{ a.name }}</option>
      </select>
      <button type="submit" :disabled="submitting" class="px-3 py-1.5 bg-teal-700 disabled:opacity-50 text-white text-xs font-medium rounded">
        {{ submitting ? "..." : "Record" }}
      </button>
    </form>
    <div v-if="error" role="alert" class="text-xs text-rose-600">{{ error }}</div>

    <div v-if="!transactions.length" class="py-6 text-center text-xs text-slate-500">No cash transactions recorded.</div>
    <div v-else class="divide-y divide-slate-100 text-xs max-h-64 overflow-y-auto">
      <div v-for="tx in transactions.slice(0, 12)" :key="tx.id" class="py-2 flex items-center justify-between gap-2">
        <div>
          <span class="font-medium text-slate-900">{{ tx.description }}</span>
          <span class="ml-2 text-slate-500">{{ tx.tx_date }} · {{ tx.category }}</span>
        </div>
        <span class="font-semibold num-tabular" :class="tx.amount >= 0 ? 'text-emerald-700' : 'text-rose-700'">
          {{ tx.amount >= 0 ? "+" : "-" }}${{ Math.abs(tx.amount).toLocaleString() }}
        </span>
      </div>
    </div>
  </div>
</template>
