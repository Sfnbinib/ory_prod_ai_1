const API = process.env.NEXT_PUBLIC_API_BASE;

if (!API) {
  throw new Error("NEXT_PUBLIC_API_BASE is not set");
}

export async function register(email: string, name?: string) {
  const res = await fetch(`${API}/public/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, name }),
  });
  if (!res.ok) {
    throw new Error(await res.text());
  }
  return res.json();
}

export async function submitSurvey(email: string, answers: Record<string, unknown>) {
  const res = await fetch(`${API}/public/survey`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, answers }),
  });
  if (!res.ok) {
    throw new Error(await res.text());
  }
  return res.json();
}

export async function createCryptoInvoice(priceCode: string) {
  const res = await fetch(`${API}/billing/cryptobot/create-invoice`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ price_code: priceCode }),
  });
  if (!res.ok) {
    throw new Error(await res.text());
  }
  return res.json() as Promise<{ pay_url: string; invoice_id: string }>;
}
