"use client";

import { useMemo, useState } from "react";

const STARTER_PROMPT = "Create a gear with 20 teeth and a center hole";

export default function HomePage() {
  const [prompt, setPrompt] = useState(STARTER_PROMPT);
  const [provider, setProvider] = useState("gemini");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [quotaError, setQuotaError] = useState("");
  const [response, setResponse] = useState(null);
  const [activeTab, setActiveTab] = useState("blender");

  const apiBase = useMemo(
    () => process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000",
    []
  );

  const onGenerate = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    setQuotaError("");

    try {
      const res = await fetch(`${apiBase}/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt, provider })
      });

      const data = await res.json();
      if (!res.ok) {
        if (res.status === 429) {
          const detail = typeof data.detail === "string" ? data.detail : "Quota exhausted";
          const retryMatch = detail.match(/retry in\s+([0-9.]+)s/i);
          const retryHint = retryMatch
            ? ` Try again in about ${Math.ceil(Number(retryMatch[1]))} seconds.`
            : "";
          setQuotaError(
            `Quota exhausted or billing not enabled for the current ${provider} project.${retryHint}`
          );
          throw new Error(detail);
        }
        throw new Error(data.detail || "Generation failed");
      }
      setResponse(data);
    } catch (err) {
      setResponse(null);
      setError(err.message || "Unexpected error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="page-shell">
      <section className="hero-card">
        <p className="eyebrow">CAD Script Studio</p>
        <h1>Design in plain language. Get real Blender and CadQuery code.</h1>
        <p className="subtitle">
          Describe your part naturally. The backend parses components and returns executable script text for both workflows.
        </p>

        <form onSubmit={onGenerate} className="prompt-form">
          <label htmlFor="provider">Provider</label>
          <select
            id="provider"
            value={provider}
            onChange={(e) => setProvider(e.target.value)}
            disabled={loading}
          >
            <option value="gemini">Gemini</option>
            <option value="groq">Groq</option>
          </select>

          <label htmlFor="prompt">Prompt</label>
          <textarea
            id="prompt"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Describe your CAD model..."
            rows={5}
          />
          <div className="form-row">
            <button type="submit" disabled={loading || !prompt.trim()}>
              {loading ? "Generating..." : "Generate Scripts"}
            </button>
            <span className="api-target">API: {apiBase}</span>
          </div>
        </form>

        {quotaError ? <p className="quota-box">{quotaError}</p> : null}
        {error ? <p className="error-box">{error}</p> : null}
      </section>

      <section className="results-grid">
        <article className="panel">
          <div className="panel-head">
            <h2>Components</h2>
          </div>
          <pre>
            {response
              ? JSON.stringify(response.components, null, 2)
              : "Run a prompt to view parsed components."}
          </pre>
        </article>

        <article className="panel panel-wide">
          <div className="panel-head">
            <h2>Generated Scripts</h2>
            <div className="tab-row">
              <button
                type="button"
                className={activeTab === "blender" ? "tab active" : "tab"}
                onClick={() => setActiveTab("blender")}
              >
                Blender
              </button>
              <button
                type="button"
                className={activeTab === "cadquery" ? "tab active" : "tab"}
                onClick={() => setActiveTab("cadquery")}
              >
                CadQuery
              </button>
            </div>
          </div>
          <pre>
            {!response
              ? "Run a prompt to view scripts."
              : activeTab === "blender"
                ? response.blender_script
                : response.cadquery_script}
          </pre>
        </article>
      </section>
    </main>
  );
}
