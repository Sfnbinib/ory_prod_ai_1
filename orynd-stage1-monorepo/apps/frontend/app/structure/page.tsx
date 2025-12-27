'use client';

import { FormEvent, useEffect, useMemo, useState } from 'react';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const MODEL_API = process.env.NEXT_PUBLIC_MODEL_API_URL || 'http://localhost:8001';

type Dataset = {
  id: number;
  name: string;
  description?: string;
  created_at: string;
};

type ModelVersion = {
  id: number;
  name: string;
  dataset_id: number;
  artifact_path?: string;
  created_at: string;
};

type Experiment = {
  id: number;
  name: string;
  model_version_id: number;
  status: string;
  metrics?: Record<string, number>;
  notes?: string;
  created_at: string;
  updated_at: string;
};

const toLocal = (value: string) => new Date(value).toLocaleString();

export default function StructurePage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [modelVersions, setModelVersions] = useState<ModelVersion[]>([]);
  const [experiments, setExperiments] = useState<Experiment[]>([]);

  const [datasetName, setDatasetName] = useState('');
  const [datasetDesc, setDatasetDesc] = useState('');

  const [modelVersionName, setModelVersionName] = useState('');
  const [modelDatasetId, setModelDatasetId] = useState<number | ''>('');
  const [artifactPath, setArtifactPath] = useState('');

  const [experimentName, setExperimentName] = useState('');
  const [experimentModelId, setExperimentModelId] = useState<number | ''>('');

  const [loadingTrain, setLoadingTrain] = useState<number | null>(null);

  const loadAll = async () => {
    const [dsRes, mvRes, expRes] = await Promise.all([
      fetch(`${MODEL_API}/datasets`, { cache: 'no-store' }),
      fetch(`${MODEL_API}/model-versions`, { cache: 'no-store' }),
      fetch(`${MODEL_API}/experiments`, { cache: 'no-store' }),
    ]);
    setDatasets(await dsRes.json());
    setModelVersions(await mvRes.json());
    setExperiments(await expRes.json());
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleDatasetSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!datasetName) return;
    const res = await fetch(`${MODEL_API}/datasets`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: datasetName, description: datasetDesc }),
    });
    if (!res.ok) {
      alert('Failed to create dataset');
      return;
    }
    setDatasetName('');
    setDatasetDesc('');
    await loadAll();
  };

  const handleModelSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!modelVersionName || modelDatasetId === '') return;
    const res = await fetch(`${MODEL_API}/model-versions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: modelVersionName,
        dataset_id: Number(modelDatasetId),
        artifact_path: artifactPath || undefined,
      }),
    });
    if (!res.ok) {
      alert('Failed to create model version');
      return;
    }
    setModelVersionName('');
    setModelDatasetId('');
    setArtifactPath('');
    await loadAll();
  };

  const handleExperimentSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!experimentName || experimentModelId === '') return;
    const res = await fetch(`${MODEL_API}/experiments`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: experimentName,
        model_version_id: Number(experimentModelId),
      }),
    });
    if (!res.ok) {
      alert('Failed to create experiment');
      return;
    }
    setExperimentName('');
    setExperimentModelId('');
    await loadAll();
  };

  const trainExperiment = async (expId: number) => {
    setLoadingTrain(expId);
    try {
      const res = await fetch(`${API}/api/jobs/train-experiment`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ experiment_id: expId }),
      });
      if (!res.ok) {
        const message = await res.text();
        alert(`Failed to launch training: ${message}`);
      }
      await loadAll();
    } finally {
      setLoadingTrain(null);
    }
  };

  const datasetsById = useMemo(() => {
    const map = new Map<number, Dataset>();
    datasets.forEach((d) => map.set(d.id, d));
    return map;
  }, [datasets]);

  const modelVersionsById = useMemo(() => {
    const map = new Map<number, ModelVersion>();
    modelVersions.forEach((m) => map.set(m.id, m));
    return map;
  }, [modelVersions]);

  return (
    <div className="container">
      <h1>Structure</h1>
      <p className="meta">Manage datasets, model versions, and experiments for Stage 1.</p>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Datasets</h2>
        <form className="form-grid" onSubmit={handleDatasetSubmit}>
          <input
            value={datasetName}
            onChange={(e) => setDatasetName(e.target.value)}
            placeholder="Dataset name"
            required
          />
          <input
            value={datasetDesc}
            onChange={(e) => setDatasetDesc(e.target.value)}
            placeholder="Description"
          />
          <button className="btn" type="submit">Create Dataset</button>
        </form>
        {datasets.map((d) => (
          <div key={d.id} className="item">
            <strong>{d.name}</strong>
            <div className="meta">#{d.id} • {d.description || 'No description'} • Created {toLocal(d.created_at)}</div>
          </div>
        ))}
        {datasets.length === 0 && <div className="meta">No datasets yet.</div>}
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Model Versions</h2>
        <form className="form-grid" onSubmit={handleModelSubmit}>
          <input
            value={modelVersionName}
            onChange={(e) => setModelVersionName(e.target.value)}
            placeholder="Model version name"
            required
          />
          <select
            value={modelDatasetId}
            onChange={(e) => setModelDatasetId(e.target.value ? Number(e.target.value) : '')}
            required
          >
            <option value="">Select dataset</option>
            {datasets.map((d) => (
              <option key={d.id} value={d.id}>{d.name}</option>
            ))}
          </select>
          <input
            value={artifactPath}
            onChange={(e) => setArtifactPath(e.target.value)}
            placeholder="Artifact path (optional)"
          />
          <button className="btn" type="submit">Create Model Version</button>
        </form>
        {modelVersions.map((m) => (
          <div key={m.id} className="item">
            <strong>{m.name}</strong>
            <div className="meta">
              #{m.id} • Dataset: {datasetsById.get(m.dataset_id)?.name || m.dataset_id} • Created {toLocal(m.created_at)}
            </div>
            {m.artifact_path && <div className="meta">Artifact: {m.artifact_path}</div>}
          </div>
        ))}
        {modelVersions.length === 0 && <div className="meta">No model versions yet.</div>}
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Experiments</h2>
        <form className="form-grid" onSubmit={handleExperimentSubmit}>
          <input
            value={experimentName}
            onChange={(e) => setExperimentName(e.target.value)}
            placeholder="Experiment name"
            required
          />
          <select
            value={experimentModelId}
            onChange={(e) => setExperimentModelId(e.target.value ? Number(e.target.value) : '')}
            required
          >
            <option value="">Select model version</option>
            {modelVersions.map((m) => (
              <option key={m.id} value={m.id}>{m.name}</option>
            ))}
          </select>
          <button className="btn" type="submit">Create Experiment</button>
        </form>
        {experiments.map((exp) => (
          <div key={exp.id} className="item">
            <div className="row" style={{ justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div>
                <strong>{exp.name}</strong>
                <div className="meta">
                  #{exp.id} • Model: {modelVersionsById.get(exp.model_version_id)?.name || exp.model_version_id}
                </div>
                <div className="meta">Status: <b>{exp.status}</b> • Updated {toLocal(exp.updated_at)}</div>
                {exp.notes && <div className="meta">Notes: {exp.notes}</div>}
                {exp.metrics && (
                  <div className="meta">Metrics: {Object.entries(exp.metrics).map(([k, v]) => `${k}: ${v}`).join(', ')}</div>
                )}
              </div>
              <button
                className="btn"
                onClick={() => trainExperiment(exp.id)}
                disabled={loadingTrain === exp.id}
              >
                {loadingTrain === exp.id ? 'Starting…' : 'Train'}
              </button>
            </div>
          </div>
        ))}
        {experiments.length === 0 && <div className="meta">No experiments yet.</div>}
      </section>
    </div>
  );
}
