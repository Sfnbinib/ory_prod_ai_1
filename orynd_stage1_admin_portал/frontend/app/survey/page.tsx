"use client";

import { useEffect, useState } from "react";
import { submitSurvey } from "@/lib/api";

export default function Survey() {
  const [email, setEmail] = useState("");
  const [answers, setAnswers] = useState<{ q1: string; q2: string }>({ q1: "", q2: "" });
  const [status, setStatus] = useState("");

  useEffect(() => {
    const stored = localStorage.getItem("orynd_email");
    if (stored) setEmail(stored);
  }, []);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setStatus("Submitting…");
    try {
      await submitSurvey(email, answers);
      setStatus("Saved ✓");
    } catch (err: any) {
      setStatus(`Error: ${err.message || err}`);
    }
  }

  return (
    <main className="survey-page">
      <h2>Questionnaire</h2>
      <form onSubmit={onSubmit} style={{ display: "grid", gap: 12, maxWidth: 520 }}>
        <input
          placeholder="email"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />
        <label>
          What do you want to build?
          <input
            value={answers.q1}
            onChange={(e) =>
              setAnswers((prev) => ({ ...prev, q1: e.target.value }))
            }
          />
        </label>
        <label>
          What tools are you using now?
          <input
            value={answers.q2}
            onChange={(e) =>
              setAnswers((prev) => ({ ...prev, q2: e.target.value }))
            }
          />
        </label>
        <button type="submit">Save answers</button>
      </form>
      <p>{status}</p>
    </main>
  );
}
