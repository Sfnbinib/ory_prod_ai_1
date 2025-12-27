"use client";

import { useState } from "react";
import { createCryptoInvoice } from "@/lib/api";

const plans = [
  { code: "student", label: "Student — $15" },
  { code: "standard", label: "Standard — $20" },
  { code: "pro", label: "Pro — $35" },
];

export default function Checkout() {
  const [plan, setPlan] = useState(plans[0].code);
  const [status, setStatus] = useState("");

  async function payCrypto() {
    setStatus("Creating invoice…");
    try {
      const { pay_url } = await createCryptoInvoice(plan);
      window.location.href = pay_url;
    } catch (err: any) {
      setStatus(`Error: ${err.message || err}`);
    }
  }

  return (
    <main className="checkout-page">
      <h2>Choose your plan</h2>
      <select value={plan} onChange={(e) => setPlan(e.target.value)}>
        {plans.map((p) => (
          <option key={p.code} value={p.code}>
            {p.label}
          </option>
        ))}
      </select>
      <div style={{ display: "grid", gap: 10, marginTop: 12 }}>
        <button onClick={payCrypto}>Pay via CryptoBot (Telegram)</button>
        {/* Stripe/YooKassa buttons позже */}
      </div>
      <p>{status}</p>
    </main>
  );
}
