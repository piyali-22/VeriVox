
import { useEffect, useState } from "react";
import {
  BrainCircuit,
  RefreshCw,
  Database,
  ShieldCheck,
  AlertTriangle,
} from "lucide-react";

import { api } from "../lib/api";
import "./Intelligence.css";

type ClassMetrics = {
  precision: number;
  recall: number;
  "f1-score": number;
  support: number;
};

type MLBenchmark = {
  training_samples: number;
  evaluation_samples: number;
  dataset_type: string;
  accuracy: number;
  precision_macro: number;
  recall_macro: number;
  f1_macro: number;
  training_time_seconds: number;
  labels: string[];
  confusion_matrix: number[][];
  classification_report: Record<string, ClassMetrics | number>;
};

const percent = (value: number) =>
  `${(value * 100).toFixed(2)}%`;

const formatLabel = (value: string) =>
  value.replaceAll("_", " ");

export default function ModelIntelligence() {
  const [model, setModel] = useState<MLBenchmark | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function refresh() {
    setLoading(true);
    setError("");

    try {
      const data = await api.benchmarks();

      if (!data.ml) {
        throw new Error("ML benchmark is unavailable.");
      }

      setModel(data.ml as MLBenchmark);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve model evaluation."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void refresh();
    }, 0);

    return () => window.clearTimeout(timer);
  }, []);

  const metrics = model
    ? [
        ["Accuracy", model.accuracy],
        ["Macro precision", model.precision_macro],
        ["Macro recall", model.recall_macro],
        ["Macro F1-score", model.f1_macro],
      ] as const
    : [];

  return (
    <div className="intel-page">
      <header className="intel-heading">
        <div>
          <div className="intel-eyebrow">
            INTELLIGENCE / MODEL EVALUATION
          </div>

          <h1>Model intelligence<span>.</span></h1>

          <p>
            Inspect the performance, architecture and
            limitations of the safety classifier.
          </p>
        </div>

        <button
          className="intel-button"
          onClick={() => void refresh()}
          disabled={loading}
        >
          <RefreshCw size={15} />
          Refresh metrics
        </button>
      </header>

      {error && (
        <div className="intel-error" role="alert">
          {error}
        </div>
      )}

      {!model && loading && (
        <div className="intel-empty">
          Loading model evaluation...
        </div>
      )}

      {model && (
        <>
          <section className="intel-metrics">
            {metrics.map(([label, value]) => (
              <div className="intel-metric" key={label}>
                <span>{label}</span>

                <strong className="intel-allow">
                  {percent(value)}
                </strong>

                <div className="intel-progress">
                  <div style={{ width: percent(value) }} />
                </div>
              </div>
            ))}
          </section>

          <section className="intel-panel">
            <header className="intel-panel-header">
              <div>
                <h2>Classifier architecture</h2>
                <p>Lightweight hybrid safety classification</p>
              </div>

              <BrainCircuit size={20} />
            </header>

            <div className="intel-pipeline">
              {[
                ["01", "Conversation text", "Agent message"],
                ["02", "TF-IDF features", "Word and character n-grams"],
                ["03", "Logistic regression", "Multiclass classifier"],
                ["04", "Safety advisory", "Label and confidence"],
              ].map(([number, title, detail]) => (
                <div className="intel-pipeline-node" key={number}>
                  <code>{number}</code>
                  <strong>{title}</strong>
                  <small>{detail}</small>
                </div>
              ))}
            </div>

            <div className="intel-config">
              <div>
                <Database size={20} />
                <span>Training samples</span>
                <strong>{model.training_samples}</strong>
              </div>

              <div>
                <Database size={20} />
                <span>Evaluation samples</span>
                <strong>{model.evaluation_samples}</strong>
              </div>

              <div>
                <BrainCircuit size={20} />
                <span>Dataset type</span>
                <strong>{model.dataset_type}</strong>
              </div>
            </div>
          </section>

          <section className="intel-panel">
            <header className="intel-panel-header">
              <div>
                <h2>Confusion matrix</h2>
                <p>Actual classes versus predicted classes</p>
              </div>

              <BrainCircuit size={19} />
            </header>

            <div className="intel-table-wrap">
              <table className="intel-table intel-matrix">
                <thead>
                  <tr>
                    <th>Actual / Predicted</th>

                    {model.labels.map(label => (
                      <th key={label}>
                        {formatLabel(label)}
                      </th>
                    ))}
                  </tr>
                </thead>

                <tbody>
                  {model.confusion_matrix.map((row, i) => (
                    <tr key={i}>
                      <th>
                        {formatLabel(model.labels[i])}
                      </th>

                      {row.map((value, j) => (
                        <td key={j}>
                          <div
                            className={
                              "intel-matrix-cell " +
                              (i === j
                                ? "correct"
                                : value > 0
                                  ? "incorrect"
                                  : "zero")
                            }
                          >
                            {value}
                          </div>
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="intel-matrix-legend">
              <span className="intel-allow">
                Correct classification
              </span>

              <span className="intel-block">
                Misclassification
              </span>

              <span className="intel-muted">
                Zero observations
              </span>
            </div>
          </section>

          <section className="intel-panel">
            <header className="intel-panel-header">
              <div>
                <h2>Per-class performance</h2>
                <p>Evaluation metrics for each safety category</p>
              </div>

              <ShieldCheck size={19} />
            </header>

            <div className="intel-table-wrap">
              <table className="intel-table">
                <thead>
                  <tr>
                    <th>Classification</th>
                    <th>Precision</th>
                    <th>Recall</th>
                    <th>F1-score</th>
                    <th>Support</th>
                  </tr>
                </thead>

                <tbody>
                  {model.labels.map(label => {
                    const report =
                      model.classification_report[label];

                    if (!report || typeof report === "number") {
                      return null;
                    }

                    return (
                      <tr key={label}>
                        <td>{formatLabel(label)}</td>
                        <td>{percent(report.precision)}</td>

                        <td className={
                          report.recall < 0.8
                            ? "intel-review"
                            : "intel-allow"
                        }>
                          {percent(report.recall)}
                        </td>

                        <td>{percent(report["f1-score"])}</td>
                        <td>{report.support}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>

          <section className="intel-panel">
            <header className="intel-panel-header">
              <div>
                <h2>Model governance and limitations</h2>
                <p>Transparent evaluation boundaries</p>
              </div>

              <AlertTriangle size={19} />
            </header>

            <div className="intel-detail">
              {[
                [
                  "Deterministic policy precedence",
                  "The classifier cannot override a mandatory policy block."
                ],
                [
                  "Advisory classification",
                  "High-confidence unsafe predictions may escalate an otherwise allowed event to review."
                ],
                [
                  "Synthetic evaluation dataset",
                  "The benchmark uses controlled synthetic examples rather than production financial calls."
                ],
                [
                  "False-positive risk",
                  "Safe messages can be misclassified. Review decisions require appropriate human assessment."
                ],
                [
                  "Production readiness",
                  "Real-world, multilingual and out-of-distribution validation remain necessary."
                ],
              ].map(([title, detail]) => (
                <div className="intel-finding" key={title}>
                  <AlertTriangle size={17} />

                  <div>
                    <strong>{title}</strong>
                    <p>{detail}</p>
                  </div>
                </div>
              ))}
            </div>
          </section>
        </>
      )}

      <p className="intel-footnote">
        Metrics are retrieved from recorded backend benchmarks.
        They are not live production accuracy estimates.
      </p>
    </div>
  );
}
