import React, { useState } from "react";
import { motion } from "framer-motion";
import { RadialBarChart, RadialBar, ResponsiveContainer, Tooltip } from "recharts";
import { useStore } from "../store/useStore";

function AccuracyChart({ accuracy }) {
  const data = [{ name: "Accuracy", value: accuracy, fill: "url(#accGrad)" }];
  return (
    <div style={{ height: 160, position: "relative" }}>
      <ResponsiveContainer width="100%" height="100%">
        <RadialBarChart innerRadius="60%" outerRadius="100%" data={data} startAngle={90} endAngle={-270}>
          <defs>
            <linearGradient id="accGrad" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="#00f5ff" />
              <stop offset="100%" stopColor="#7c3aed" />
            </linearGradient>
          </defs>
          <RadialBar background={{ fill: "#151530" }} dataKey="value" cornerRadius={8} max={100} />
        </RadialBarChart>
      </ResponsiveContainer>
      <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center" }}>
        <div style={{ fontFamily: "var(--font-display)", fontSize: 28, fontWeight: 700, color: "var(--cyan)" }}>{accuracy.toFixed(1)}%</div>
        <div style={{ fontSize: 10, color: "var(--text-muted)" }}>ACCURACY</div>
      </div>
    </div>
  );
}

export default function MLTraining() {
  const {
    mlRecording, mlCurrentLabel, mlDatasetSize, mlClassCounts,
    mlModelTrained, mlAccuracy, mlTrainingProgress, mlTrainingStatus,
    send,
  } = useStore();

  const [newLabel, setNewLabel] = useState("");

  const startRecord = () => {
    if (!newLabel.trim()) return;
    send({ type: "ml_start_record", label: newLabel.trim() });
  };

  const stopRecord = () => send({ type: "ml_stop_record" });
  const trainModel = () => send({ type: "ml_train" });

  const classEntries = Object.entries(mlClassCounts);

  return (
    <div>
      <div className="page-header fade-up">
        <h1>ML Training</h1>
        <p>Record gesture samples and train your personalized gesture classifier</p>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
        {/* Record panel */}
        <div className="card fade-up">
          <div className="card__title"><span className="card__title-dot" /> Record Gesture Samples</div>

          <div style={{ marginBottom: 14 }}>
            <label style={{ fontSize: 12, color: "var(--text-muted)", display: "block", marginBottom: 6 }}>Gesture Label</label>
            <input
              value={newLabel}
              onChange={(e) => setNewLabel(e.target.value)}
              placeholder="e.g. thumbs_up, wave, peace"
              style={{
                width: "100%", padding: "9px 12px",
                background: "var(--bg-elevated)", border: "1px solid var(--border)",
                borderRadius: 8, color: "var(--text-primary)", fontSize: 13, outline: "none",
              }}
              onKeyDown={(e) => e.key === "Enter" && !mlRecording && startRecord()}
            />
          </div>

          <div style={{ display: "flex", gap: 8 }}>
            {!mlRecording ? (
              <button className="btn btn-primary w-full" onClick={startRecord}>
                🔴 Start Recording
              </button>
            ) : (
              <motion.button
                className="btn btn-danger w-full"
                animate={{ opacity: [1, 0.6, 1] }}
                transition={{ duration: 1, repeat: Infinity }}
                onClick={stopRecord}
              >
                ⏹ Stop Recording
              </motion.button>
            )}
          </div>

          {mlRecording && (
            <motion.div
              initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
              style={{ marginTop: 12, padding: 12, background: "rgba(239,68,68,0.08)", borderRadius: 10, border: "1px solid rgba(239,68,68,0.2)" }}
            >
              <div style={{ fontSize: 12, color: "var(--red)", fontWeight: 600 }}>● Recording: <span style={{ color: "var(--text-primary)" }}>{mlCurrentLabel}</span></div>
              <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 4 }}>
                Hold the gesture steady in front of the camera. Stop when done.
              </div>
            </motion.div>
          )}

          <div style={{ marginTop: 16, padding: 12, background: "var(--bg-elevated)", borderRadius: 10 }}>
            <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 4 }}>Total dataset</div>
            <div style={{ fontFamily: "var(--font-display)", fontSize: 24, fontWeight: 700, color: "var(--cyan)" }}>
              {mlDatasetSize} <span style={{ fontSize: 13, color: "var(--text-secondary)" }}>samples</span>
            </div>
          </div>

          {/* Class breakdown */}
          {classEntries.length > 0 && (
            <div style={{ marginTop: 14 }}>
              <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 8 }}>PER CLASS</div>
              {classEntries.map(([cls, count]) => (
                <div key={cls} style={{ marginBottom: 8 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "var(--text-secondary)", marginBottom: 4 }}>
                    <span style={{ fontFamily: "var(--font-mono)" }}>{cls}</span>
                    <span style={{ color: "var(--cyan)" }}>{count}</span>
                  </div>
                  <div className="progress-bar">
                    <div className="progress-bar__fill" style={{ width: `${ Math.min(100, (count / 200) * 100) }% ` }} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Train + stats panel */}
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <div className="card fade-up" style={{ animationDelay: "60ms" }}>
            <div className="card__title"><span className="card__title-dot" /> Train Model</div>

            <AccuracyChart accuracy={mlAccuracy} />

            {mlTrainingStatus !== "idle" && (
              <div style={{ marginTop: 12 }}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "var(--text-secondary)", marginBottom: 6 }}>
                  <span>{mlTrainingStatus}</span>
                  <span style={{ color: "var(--cyan)", fontFamily: "var(--font-mono)" }}>{mlTrainingProgress}%</span>
                </div>
                <div className="progress-bar">
                  <div className="progress-bar__fill" style={{ width: `${ mlTrainingProgress }% ` }} />
                </div>
              </div>
            )}

            <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 14 }}>
              <button
                className="btn btn-primary w-full"
                onClick={trainModel}
                disabled={mlDatasetSize < 50}
              >
                🧠 Train Classifier
              </button>
              {mlDatasetSize < 50 && (
                <p style={{ fontSize: 11, color: "var(--amber)", textAlign: "center" }}>
                  Need at least 50 samples (have {mlDatasetSize})
                </p>
              )}
            </div>

            <div style={{ display: "flex", gap: 8, marginTop: 10 }}>
              <div style={{ flex: 1, padding: 12, background: "var(--bg-elevated)", borderRadius: 10, textAlign: "center" }}>
                <div style={{ fontSize: 10, color: "var(--text-muted)", marginBottom: 4 }}>MODEL</div>
                <span className={`badge ${ mlModelTrained ? "badge-active" : "badge-idle" } `}>{mlModelTrained ? "Trained" : "Untrained"}</span>
              </div>
              <div style={{ flex: 1, padding: 12, background: "var(--bg-elevated)", borderRadius: 10, textAlign: "center" }}>
                <div style={{ fontSize: 10, color: "var(--text-muted)", marginBottom: 4 }}>CLASSES</div>
                <div style={{ fontFamily: "var(--font-mono)", fontSize: 16, fontWeight: 700, color: "var(--violet-light)" }}>{classEntries.length}</div>
              </div>
            </div>
          </div>

          {/* Pipeline card */}
          <div className="card fade-up" style={{ animationDelay: "120ms" }}>
            <div className="card__title"><span className="card__title-dot" /> Training Pipeline</div>
            {[
              { icon: "📷", label: "Camera capture", desc: "Raw landmark extraction" },
              { icon: "📐", label: "Feature engineering", desc: "63-dim normalised vector" },
              { icon: "💾", label: "Dataset (CSV)", desc: "Persisted to disk" },
              { icon: "🌲", label: "Random Forest", desc: "100 trees, 15 max depth" },
              { icon: "📊", label: "Evaluation", desc: "80/20 train-test split" },
            ].map((s, i) => (
              <div key={i} style={{ display: "flex", gap: 10, padding: "7px 0", borderBottom: "1px solid var(--border)", alignItems: "center" }}>
                <span style={{ fontSize: 16 }}>{s.icon}</span>
                <div>
                  <div style={{ fontSize: 12, fontWeight: 600, color: "var(--text-primary)" }}>{s.label}</div>
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>{s.desc}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
