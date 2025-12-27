"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { fetchAccount } from "@/lib/api";

interface AccountData {
  email: string;
  plan: string;
  status: string;
  period_end: string | null;
  tokens_left: number;
}

export default function AccountPage() {
  const params = useSearchParams();
  const [email, setEmail] = useState("");
  const [data, setData] = useState<AccountData | null>(null);
  const [status, setStatus] = useState<string | null>(null);

  useEffect(() => {
    const stored = localStorage.getItem("orynd_email") || "";
    setEmail(stored);
    if (!stored) {
      setStatus("Sign up first to view your account.");
      return;
    }
    fetchAccount(stored)
      .then(setData)
      .catch((err) => setStatus(err?.message || "Unable to load account"));
  }, [params]);

  return (
    <main>
      <h1>Account</h1>
      {status && <p>{status}</p>}
      {data && (
        <div style={{ border: "1px solid #ddd", padding: 20, borderRadius: 12 }}>
          <p>Email: {data.email}</p>
          <p>Plan: {data.plan}</p>
          <p>Status: {data.status}</p>
          <p>Period ends: {data.period_end ? new Date(data.period_end).toLocaleString() : "—"}</p>
          <p>Tokens left: {data.tokens_left.toLocaleString()}</p>
        </div>
      )}
    </main>
  );
}
