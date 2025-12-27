'use client';

import { useEffect, useMemo, useState } from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import { Line } from 'react-chartjs-2';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend);

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

type RunRow = {
  id: string;
  status: string;
  created_at?: number;
  finished_at?: number;
  duration_sec?: number;
  seed?: number;
  model?: string;
  data_fingerprint?: string;
  accuracy?: number;
  f1?: number;
};

const fmt = (ts?: number) => (ts ? new Date(ts * 1000).toLocaleString() : '—');

export default function AnalyticsPage() {
  const [runs, setRuns] = useState<RunRow[]>([]);

  useEffect(() => {
    const load = async () => {
      const res = await fetch(`${API}/api/analytics/runs`, { cache: 'no-store' });
      const json = await res.json();
      setRuns(json.runs || []);
    };
    load();
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, []);

  const chartData = useMemo(() => {
    const labels = runs.map((r) => r.finished_at ? new Date(r.finished_at * 1000).toLocaleTimeString() : r.id.slice(0, 8));
    return {
      labels,
      datasets: [
        {
          label: 'Accuracy',
          data: runs.map((r) => r.accuracy ?? null),
          borderColor: '#2563eb',
          backgroundColor: 'rgba(37, 99, 235, 0.3)',
          tension: 0.3,
        },
        {
          label: 'F1 score',
          data: runs.map((r) => r.f1 ?? null),
          borderColor: '#10b981',
          backgroundColor: 'rgba(16, 185, 129, 0.3)',
          tension: 0.3,
        },
      ],
    };
  }, [runs]);

  const chartOptions = useMemo(
    () => ({
      responsive: true,
      plugins: {
        legend: { position: 'top' as const },
        title: { display: true, text: 'Run Metrics Over Time' },
      },
      scales: {
        y: { beginAtZero: true, suggestedMax: 1 },
      },
    }),
    []
  );

  return (
    <div className="container">
      <h1>Analytics</h1>
      <p className="meta">Visualise accuracy and F1 score for recent runs.</p>

      <div className="card">
        {runs.length > 0 ? <Line data={chartData} options={chartOptions} /> : <div className="meta">No runs to chart yet.</div>}
      </div>

      <div className="card">
        <table className="table">
          <thead>
            <tr>
              <th>Run</th>
              <th>Status</th>
              <th>Accuracy</th>
              <th>F1</th>
              <th>Duration (s)</th>
              <th>Created</th>
              <th>Finished</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => (
              <tr key={run.id}>
                <td>{run.id.slice(0, 8)}</td>
                <td>{run.status}</td>
                <td>{run.accuracy ?? '—'}</td>
                <td>{run.f1 ?? '—'}</td>
                <td>{run.duration_sec ?? '—'}</td>
                <td>{fmt(run.created_at)}</td>
                <td>{fmt(run.finished_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {runs.length === 0 && <div className="meta">No runs recorded yet.</div>}
      </div>
    </div>
  );
}
