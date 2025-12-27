
'use client';

import { useCallback, useEffect, useState } from 'react';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

type Job = {
  id: string;
  type: string;
  status: string;
  seed?: number;
  created_at?: number;
  finished_at?: number;
  metrics?: { accuracy: number; f1: number };
  error?: string;
  experiment_id?: number;
};

type Summary = {
  count: number;
  best: null | { accuracy?: number; f1?: number; id_acc?: string; id_f1?: string };
  avg: null | { accuracy?: number; f1?: number };
  last: null | Record<string, unknown>;
};

const formatTs = (value?: number) => (value ? new Date(value * 1000).toLocaleString() : '—');

export default function RunsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [loading, setLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  const refresh = useCallback(async () => {
    setRefreshing(true);
    try {
      const [jobsRes, summaryRes] = await Promise.all([
        fetch(`${API}/api/jobs`, { cache: 'no-store' }),
        fetch(`${API}/api/analytics/summary`, { cache: 'no-store' }),
      ]);
      const jobsJson = await jobsRes.json();
      const summaryJson = await summaryRes.json();
      setJobs(jobsJson.jobs || []);
      setSummary(summaryJson || null);
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    const t = setInterval(refresh, 3000);
    return () => clearInterval(t);
  }, [refresh]);

  const launch = async () => {
    setLoading(true);
    try {
      await fetch(`${API}/api/jobs/train`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ seed: 42 }),
      });
      await refresh();
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container">
      <h1>Runs</h1>
      <p className="meta">Launch baseline training and monitor recent jobs & metrics.</p>

      <div className="row" style={{ margin: '12px 0 24px' }}>
        <button className="btn" onClick={launch} disabled={loading}>
          {loading ? 'Launching…' : 'Launch Baseline Run'}
        </button>
        <button className="btn" onClick={refresh} disabled={refreshing}>
          {refreshing ? 'Refreshing…' : 'Refresh'}
        </button>
      </div>

      {summary && summary.count > 0 && (
        <div className="card">
          <strong>Run Summary</strong>
          <div className="meta">Total runs: {summary.count}</div>
          <div className="meta">
            Best accuracy: {summary.best?.accuracy ?? '—'} ({summary.best?.id_acc?.slice(0, 8) ?? 'n/a'})
          </div>
          <div className="meta">
            Best F1: {summary.best?.f1 ?? '—'} ({summary.best?.id_f1?.slice(0, 8) ?? 'n/a'})
          </div>
          <div className="meta">
            Avg accuracy: {summary.avg?.accuracy ?? '—'} • Avg F1: {summary.avg?.f1 ?? '—'}
          </div>
        </div>
      )}

      {jobs.map((j) => (
        <div key={j.id} className="card">
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <strong>Job #{j.id.slice(0, 8)}</strong>
            <span>Status: <b>{j.status}</b></span>
          </div>
          <div className="meta">
            Type: {j.type} • Seed: {j.seed ?? '—'} • Created: {formatTs(j.created_at)} • Finished: {formatTs(j.finished_at)}
          </div>
          {j.experiment_id !== undefined && (
            <div className="meta">Linked experiment: #{j.experiment_id}</div>
          )}
          {j.metrics && (
            <div style={{ marginTop: 8 }}>
              <div>Accuracy: <b>{j.metrics.accuracy}</b></div>
              <div>F1: <b>{j.metrics.f1}</b></div>
            </div>
          )}
          {j.error && <div style={{ color: 'crimson', marginTop: 8 }}>Error: {j.error}</div>}
        </div>
      ))}

      {jobs.length === 0 && <div className="card">No jobs yet. Launch your first run.</div>}
    </div>
  );
}
