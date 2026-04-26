"use client";

import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_API ?? "http://localhost:8000";

type Violation = {
  column: string;
  expectation: string;
  observed: unknown;
  sample_failures: unknown[];
};

type ValidateResponse = {
  pass: boolean;
  contract_id: string;
  producer_team: string;
  contract_version: number;
  compliance_pct: number;
  violations: Violation[];
  sla_breach: boolean;
  sla: Record<string, unknown>;
  drift_summary: Record<string, { method: string; severity: string }>;
};

type Dashboard = {
  contract_compliance_pct: number;
  breach_history: Array<{
    ts: string;
    table: string;
    producer_team: string;
    compliance_pct: number;
    sla_breach: boolean;
    n_violations: number;
  }>;
};

const TABLES = ["customers", "orders", "products", "events", "payments"];

const DEMO_BATCHES: Record<string, Array<Record<string, unknown>>> = {
  orders: [
    { order_id: 1, customer_id: 10, ts: "2024-06-01T10:00:00", amount: 12.5, currency: "USD", status: "paid" },
    { order_id: 2, customer_id: 11, ts: "2024-06-01T10:05:00", amount: 9.0, currency: "AED", status: "created" },
    { order_id: 3, customer_id: 12, ts: "2024-06-01T10:08:00", amount: -5.0, currency: "USD", status: "paid" },
  ],
  customers: [
    { customer_id: 1, signup_date: "2024-01-01", country: "AE", tier: "gold", lifetime_value: 1200.5, email_hash: "h1234567890" },
    { customer_id: 2, signup_date: "2024-01-02", country: "US", tier: "platinum", lifetime_value: 800.0, email_hash: "h0987654321" },
  ],
  products: [
    { sku: "SKU-000001", category: "apparel", price: 19.99, weight_g: 250.0 },
    { sku: "SKU-000002", category: "automotive", price: 99.0, weight_g: 1500.0 },
  ],
  events: [
    { event_id: 1, ts: "2024-06-01T10:00:00", user_id: 100, event_name: "page_view", props_json: "{}" },
    { event_id: 2, ts: "2024-06-01T10:01:00", user_id: 101, event_name: "Page View!", props_json: "{}" },
  ],
  payments: [
    { payment_id: 1, order_id: 1, ts: "2024-06-01T10:00:00", amount: 12.5, gateway: "stripe", status: "succeeded" },
    { payment_id: 2, order_id: 2, ts: "2024-06-01T10:05:00", amount: 9.0, gateway: null, status: "pending" },
  ],
};

function severityColor(sev: string): string {
  if (sev === "alert") return "bg-red-500";
  if (sev === "warn") return "bg-amber-500";
  return "bg-emerald-500";
}

function complianceBand(pct: number): string {
  if (pct >= 99) return "bg-emerald-500";
  if (pct >= 95) return "bg-amber-500";
  return "bg-red-500";
}

export default function Home() {
  const [contract, setContract] = useState<string>("orders");
  const [resp, setResp] = useState<ValidateResponse | null>(null);
  const [dash, setDash] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetch(`${API}/sla_dashboard`).then((r) => r.json()).then(setDash).catch(() => null);
  }, [resp]);

  async function runValidate() {
    setLoading(true);
    try {
      const body = { contract_id: contract, rows: DEMO_BATCHES[contract] };
      const r = await fetch(`${API}/validate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      setResp(await r.json());
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen p-8 max-w-5xl mx-auto">
      <h1 className="text-3xl font-bold">Data Contracts + GE</h1>
      <p className="opacity-70 mb-6">
        Catch schema drift, expectation breaks, and SLA misses before the dashboard moves.
      </p>

      <section className="mb-8">
        <div className="text-xs uppercase opacity-60 mb-2">Contract browser</div>
        <div className="flex flex-wrap gap-2">
          {TABLES.map((t) => (
            <button
              key={t}
              onClick={() => setContract(t)}
              className={`rounded-xl px-3 py-1.5 text-sm border ${
                contract === t ? "bg-black text-white" : "bg-white text-black"
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        <button
          onClick={runValidate}
          disabled={loading}
          className="mt-4 rounded-xl px-4 py-2 bg-black text-white disabled:opacity-50"
        >
          {loading ? "Validating..." : `Validate demo ${contract} batch`}
        </button>
      </section>

      {dash && (
        <section className="mb-8 rounded-2xl border p-4">
          <div className="text-xs uppercase opacity-60">SLA gauge - rolling compliance</div>
          <div className="mt-2 flex items-center gap-3">
            <div className="text-3xl font-semibold">{dash.contract_compliance_pct.toFixed(1)}%</div>
            <div className={`h-3 w-32 rounded-full ${complianceBand(dash.contract_compliance_pct)}`} />
          </div>
          <div className="mt-4 text-xs uppercase opacity-60">Recent breaches</div>
          <ul className="mt-2 space-y-1 text-sm">
            {dash.breach_history.slice(-5).map((b, i) => (
              <li key={i} className="flex justify-between">
                <span>
                  {b.table} - {b.producer_team}
                </span>
                <span className="opacity-60">
                  {b.n_violations} violation(s) - {b.compliance_pct.toFixed(1)}%
                </span>
              </li>
            ))}
            {dash.breach_history.length === 0 && (
              <li className="opacity-60">no breaches recorded yet.</li>
            )}
          </ul>
        </section>
      )}

      {resp && (
        <section className="grid gap-4">
          <div className="rounded-2xl border p-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-xs uppercase opacity-60">Result</div>
                <div className="text-2xl font-semibold">
                  {resp.pass ? "PASS" : "FAIL"} - {resp.contract_id} v{resp.contract_version}
                </div>
                <div className="text-xs opacity-60">producer: {resp.producer_team}</div>
              </div>
              <div className="text-right">
                <div className="text-xs uppercase opacity-60">Compliance</div>
                <div className="text-2xl font-semibold">{resp.compliance_pct.toFixed(1)}%</div>
              </div>
            </div>
          </div>

          <div className="rounded-2xl border p-4">
            <div className="text-xs uppercase opacity-60">Violation feed</div>
            <ul className="mt-2 divide-y">
              {resp.violations.length === 0 && <li className="py-2 text-sm opacity-60">none</li>}
              {resp.violations.map((v, i) => (
                <li key={i} className="py-2 text-sm">
                  <div className="font-mono">{v.column}</div>
                  <div className="opacity-60">{v.expectation}</div>
                  <div className="text-xs">samples: {JSON.stringify(v.sample_failures)}</div>
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-2xl border p-4">
            <div className="text-xs uppercase opacity-60">Drift summary</div>
            <ul className="mt-2 grid grid-cols-2 gap-2 text-sm">
              {Object.entries(resp.drift_summary).map(([col, d]) => (
                <li key={col} className="flex items-center gap-2">
                  <span className={`h-2 w-2 rounded-full ${severityColor(d.severity)}`} />
                  <span className="font-mono">{col}</span>
                  <span className="opacity-60">{d.method}</span>
                </li>
              ))}
              {Object.keys(resp.drift_summary).length === 0 && (
                <li className="opacity-60">no reference batch supplied.</li>
              )}
            </ul>
          </div>

          <div className="rounded-2xl border p-4">
            <div className="text-xs uppercase opacity-60">SLA</div>
            <pre className="text-xs mt-2 whitespace-pre-wrap">{JSON.stringify(resp.sla, null, 2)}</pre>
          </div>
        </section>
      )}
    </main>
  );
}
