export interface CashUser {
  email: string;
  full_name: string;
  role: "OWNER" | "FINANCE_MANAGER" | "VIEWER";
}

export interface ForecastPoint {
  date: string;
  base: number;
  optimistic: number;
  stress: number;
  scheduled_net: number;
}

export interface ForecastResponse {
  starting_cash: number;
  minimum_buffer: number;
  min_projected_base: number;
  runway_days: number;
  shortfall_count: number;
  first_shortfall: { date: string; projected_balance: number; deficit: number } | null;
  late_payment_alerts: Array<{ invoice_id: string; counterparty: string; amount: number; days_overdue: number }>;
  timeline: ForecastPoint[];
}

export interface InvoiceItem {
  id: string;
  direction: "RECEIVABLE" | "PAYABLE";
  counterparty: string;
  category: string;
  amount: number;
  due_date: string;
  status: string;
}

export function useCashflowApi() {
  const config = useRuntimeConfig();
  const apiBase = config.public.apiBase;

  const getToken = () => (import.meta.client ? localStorage.getItem("cashflow_token") : null);
  const setToken = (tok: string) => {
    if (import.meta.client) localStorage.setItem("cashflow_token", tok);
  };
  const clearToken = () => {
    if (import.meta.client) localStorage.removeItem("cashflow_token");
  };

  async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const headers = new Headers(options.headers || {});
    if (!headers.has("Content-Type")) headers.set("Content-Type", "application/json");
    const token = getToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
    const res = await fetch(`${apiBase}${path}`, { ...options, headers });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
    return data as T;
  }

  return { getToken, setToken, clearToken, request };
}
