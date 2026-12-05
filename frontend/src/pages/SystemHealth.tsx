
import { useEffect, useState } from "react";
import {
  Activity,
  Server,
  Database,
  BrainCircuit,
  ShieldCheck,
  RefreshCw,
  Gauge,
  Clock3,
  AlertTriangle,
  Cpu,
} from "lucide-react";

import { api, type Health } from "../lib/api";
import "./Intelligence.css";
import "./SystemHealth.css";

type Workload = {
  total_events: number;
  elapsed_seconds: number;
  events_per_second: number;

  latency_ms: {
    mean: number;
    p50: number;
    p95: number;
    p99: number;
    maximum: number;
  };

  decisions: {
    allow: number;
    review: number;
    block: number;
  };

  ml_statuses: Record<string, number>;

  python_traced_memory: {
    current_mb: number;
    peak_mb: number;
  };

  state_sequence_verified: boolean;
  ml_enabled: boolean;
};

type Performance = {
  benchmark: string;
  generated_at: string;

  environment: {
    platform: string;
    processor: string;
    python: string;
  };

  deterministic: Workload;
  hybrid: Workload;
  limitations: string[];
};

const number = (value: number) =>
  value.toLocaleString("en-IN");

function WorkloadPanel({
  title,
  description,
  data,
}: {
  title: string;
  description: string;
  data: Workload;
}) {
  const total = data.total_events;

  return (
    <section className="intel-panel">
      <header className="intel-panel-header">
        <div>
          <h2>{title}</h2>
          <p>{description}</p>
        </div>

        <Gauge size={20} />
      </header>

      <div className="sh-workload">
        <div className="sh-throughput">
          <span>PROCESSING THROUGHPUT</span>

          <strong>
            {number(data.events_per_second)}
          </strong>

          <small>events per second</small>
        </div>

        <div className="sh-data-grid">
          <div>
            <span>Events evaluated</span>
            <strong>{number(total)}</strong>
          </div>

          <div>
            <span>Execution time</span>
            <strong>
              {data.elapsed_seconds.toFixed(2)} s
            </strong>
          </div>

          <div>
            <span>Peak traced memory</span>
            <strong>
              {data.python_traced_memory.peak_mb} MB
            </strong>
          </div>

          <div>
            <span>Sequence integrity</span>
            <strong className={
              data.state_sequence_verified
                ? "intel-allow"
                : "intel-block"
            }>
              {data.state_sequence_verified
                ? "Verified"
                : "Failed"}
            </strong>
          </div>
        </div>

        <div className="sh-subheading">
          Decision distribution
        </div>

        <div className="sh-distribution">
          {(["allow", "review", "block"] as const)
            .map(decision => (
              <div
                key={decision}
                className={`sh-segment ${decision}`}
                style={{
                  width: `${
                    total
                      ? data.decisions[decision] / total * 100
                      : 0
                  }%`,
                }}
                title={
                  `${decision}: ${data.decisions[decision]}`
                }
              />
            ))}
        </div>

        <div className="sh-legend">
          {(["allow", "review", "block"] as const)
            .map(decision => (
              <div key={decision}>
                <span className={`sh-dot ${decision}`} />

                <span>{decision.toUpperCase()}</span>

                <strong>
                  {number(data.decisions[decision])}
                </strong>
              </div>
            ))}
        </div>
      </div>
    </section>
  );
}

export default function SystemHealth() {
  const [health, setHealth] =
    useState<Health | null>(null);

  const [performance, setPerformance] =
    useState<Performance | null>(null);

  const [loading, setLoading] = useState(true);
  const [healthError, setHealthError] = useState("");
  const [benchmarkError, setBenchmarkError] = useState("");
  const [updated, setUpdated] = useState("");

  async function refresh() {
    setLoading(true);
    setHealthError("");
    setBenchmarkError("");

    const [healthResult, benchmarkResult] =
      await Promise.allSettled([
        api.health(),
        api.benchmarks(),
      ]);

    if (healthResult.status === "fulfilled") {
      setHealth(healthResult.value);
      setUpdated(new Date().toLocaleString());
    } else {
      setHealth(null);
      setHealthError("Unable to reach the backend.");
    }

    if (benchmarkResult.status === "fulfilled") {
      const result = benchmarkResult.value.performance;

      setPerformance(
        result ? result as Performance : null
      );
    } else {
      setBenchmarkError(
        "Unable to retrieve performance benchmarks."
      );
    }

    setLoading(false);
  }

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void refresh();
    }, 0);

    return () => window.clearTimeout(timer);
  }, []);

  const totalEvents = performance
    ? performance.deterministic.total_events +
      performance.hybrid.total_events
    : 0;

  const latencyRows = [
    ["Mean", "mean"],
    ["P50", "p50"],
    ["P95", "p95"],
    ["P99", "p99"],
    ["Maximum", "maximum"],
  ] as const;

  const services = [
    {
      name: "Safety gateway",
      detail: "FastAPI evaluation service",
      icon: Server,
      status: health?.status ?? "Unknown",
      healthy: health?.status === "healthy",
    },
    {
      name: "Audit database",
      detail: "SQLite persistence",
      icon: Database,
      status: health?.database ?? "Unknown",
      healthy: health?.database === "available",
    },
    {
      name: "ML classifier",
      detail: "Advisory classification",
      icon: BrainCircuit,
      status: health
        ? health.ml_enabled ? "Enabled" : "Disabled"
        : "Unknown",
      healthy: health?.ml_enabled === true,
    },
    {
      name: "Execution environment",
      detail: "Controlled demonstration",
      icon: ShieldCheck,
      status: health?.mode ?? "Unknown",
      healthy: health?.mode === "local_demo",
    },
  ];

  return (
    <div className="intel-page">
      <header className="intel-heading">
        <div>
          <div className="intel-eyebrow">
            SYSTEM / OBSERVABILITY
          </div>

          <h1>System health<span>.</span></h1>

          <p>
            Service availability, processing performance
            and benchmark transparency.
          </p>
        </div>

        <button
          className="intel-button"
          disabled={loading}
          onClick={() => void refresh()}
        >
          <RefreshCw size={15} />

          {loading ? "Checking..." : "Refresh status"}
        </button>
      </header>

      {healthError && (
        <div className="intel-error" role="alert">
          {healthError}
        </div>
      )}

      {benchmarkError && (
        <div className="intel-error" role="alert">
          {benchmarkError}
        </div>
      )}

      <section className="sh-services">
        {services.map(service => {
          const Icon = service.icon;

          return (
            <article
              className="sh-service"
              key={service.name}
            >
              <div className="sh-service-top">
                <div className="sh-service-icon">
                  <Icon size={20} />
                </div>

                <span className={
                  service.healthy
                    ? "sh-status online"
                    : "sh-status unknown"
                }>
                  <span />
                  {service.status.replaceAll("_", " ")}
                </span>
              </div>

              <h3>{service.name}</h3>
              <p>{service.detail}</p>
            </article>
          );
        })}
      </section>

      {updated && (
        <div className="sh-updated">
          <Clock3 size={13} />
          Last successful health check: {updated}
        </div>
      )}

      {performance && (
        <>
          <section className="sh-performance-banner">
            <div>
              <div className="intel-eyebrow">
                RECORDED PERFORMANCE BENCHMARK
              </div>

              <h2>{number(totalEvents)}</h2>

              <p>
                Events evaluated across deterministic
                and hybrid workloads.
              </p>
            </div>

            <Activity size={46} />
          </section>

          <div className="sh-workload-grid">
            <WorkloadPanel
              title="Deterministic engine"
              description="Policy rules and NLP"
              data={performance.deterministic}
            />

            <WorkloadPanel
              title="Hybrid engine"
              description="Policy rules, NLP and ML"
              data={performance.hybrid}
            />
          </div>

          <section className="intel-panel">
            <header className="intel-panel-header">
              <div>
                <h2>Latency comparison</h2>

                <p>
                  Recorded internal processing times
                </p>
              </div>

              <Gauge size={19} />
            </header>

            <div className="intel-table-wrap">
              <table className="intel-table">
                <thead>
                  <tr>
                    <th>Metric</th>
                    <th>Deterministic</th>
                    <th>Hybrid + ML</th>
                  </tr>
                </thead>

                <tbody>
                  {latencyRows.map(([label, key]) => (
                    <tr key={key}>
                      <td>{label}</td>

                      <td className="mono">
                        {performance.deterministic
                          .latency_ms[key].toFixed(4)} ms
                      </td>

                      <td className="mono">
                        {performance.hybrid
                          .latency_ms[key].toFixed(4)} ms
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="sh-latency-chart">
              {latencyRows
                .filter(([, key]) => key !== "maximum")
                .map(([label, key]) => {
                  const deterministic =
                    performance.deterministic
                      .latency_ms[key];

                  const hybrid =
                    performance.hybrid.latency_ms[key];

                  const max = Math.max(
                    performance.deterministic.latency_ms.p99,
                    performance.hybrid.latency_ms.p99,
                    0.001
                  );

                  return (
                    <div className="sh-chart-row" key={key}>
                      <span>{label}</span>

                      <div className="sh-chart-bars">
                        <div
                          className="sh-chart-bar deterministic"
                          style={{
                            width: `${deterministic / max * 100}%`,
                          }}
                          title={`${deterministic} ms`}
                        />

                        <div
                          className="sh-chart-bar hybrid"
                          style={{
                            width: `${hybrid / max * 100}%`,
                          }}
                          title={`${hybrid} ms`}
                        />
                      </div>
                    </div>
                  );
                })}

              <div className="sh-chart-legend">
                <span>
                  <i className="deterministic" />
                  Deterministic
                </span>

                <span>
                  <i className="hybrid" />
                  Hybrid + ML
                </span>
              </div>
            </div>
          </section>

          <section className="intel-panel">
            <header className="intel-panel-header">
              <div>
                <h2>ML execution statistics</h2>
                <p>Hybrid workload classifier outcomes</p>
              </div>

              <BrainCircuit size={19} />
            </header>

            <div className="sh-data-grid sh-ml-grid">
              {Object.entries(
                performance.hybrid.ml_statuses
              ).map(([status, count]) => (
                <div key={status}>
                  <span>{status}</span>
                  <strong>{number(count)}</strong>
                </div>
              ))}
            </div>
          </section>

          <section className="intel-panel">
            <header className="intel-panel-header">
              <div>
                <h2>Benchmark environment</h2>
                <p>Reproducibility information</p>
              </div>

              <Cpu size={19} />
            </header>

            <div className="sh-environment">
              <div>
                <span>Platform</span>
                <strong>
                  {performance.environment.platform}
                </strong>
              </div>

              <div>
                <span>Processor</span>
                <strong>
                  {performance.environment.processor}
                </strong>
              </div>

              <div>
                <span>Python</span>
                <strong>
                  {performance.environment.python}
                </strong>
              </div>

              <div>
                <span>Generated at</span>
                <strong>
                  {new Date(
                    performance.generated_at
                  ).toLocaleString()}
                </strong>
              </div>
            </div>
          </section>

          <section className="intel-panel">
            <header className="intel-panel-header">
              <div>
                <h2>Measurement boundaries</h2>
                <p>Interpretation and limitations</p>
              </div>

              <AlertTriangle size={19} />
            </header>

            <div className="sh-limitations">
              {performance.limitations.map(item => (
                <div key={item}>
                  <AlertTriangle size={15} />
                  <span>{item}</span>
                </div>
              ))}
            </div>
          </section>
        </>
      )}

      {!performance && !loading && (
        <div className="intel-empty">
          Performance benchmark unavailable.
        </div>
      )}

      <p className="intel-footnote">
        Service health is checked through the live API.
        Performance measurements are recorded benchmark
        results, not live production telemetry.
      </p>
    </div>
  );
}
