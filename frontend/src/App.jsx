"use client";

import { useEffect, useMemo, useState } from "react";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:3001";
const keypadKeys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "0", "#"];
const demoFlows = [
  { label: "Confirm", caseNumber: 1, rawValue: "1" },
  { label: "Cancel", caseNumber: 2, rawValue: "2" },
  { label: "Reschedule", caseNumber: 3, rawValue: "3" },
  { label: "Wrong key", caseNumber: 4, rawValue: "7" },
  { label: "No answer", caseNumber: 5, inputType: "no-answer" },
];

const stateLabels = {
  ringing: "Ringing",
  connected: "Connected",
  waiting_for_response: "Waiting for response",
  confirmed: "Confirmed",
  cancelled: "Cancelled",
  reschedule_requested: "Reschedule requested",
  invalid_input: "Invalid input",
  no_answer: "No answer",
  ended: "Call ended",
};

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function apiRequest(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      headers: { "Content-Type": "application/json", ...options.headers },
      ...options,
    });
  } catch {
    throw new Error(
      `Cannot reach the call backend at ${API_URL}. Start the FastAPI backend and retry.`,
    );
  }
  const body = await response.json();
  if (!response.ok) {
    throw new Error(body.detail || "The call service returned an error.");
  }
  return body;
}

function StatusBadge({ state }) {
  return (
    <span className={`status-badge status-${state}`}>
      <span className="status-dot" />
      {stateLabels[state] || state}
    </span>
  );
}

function Timeline({ events }) {
  return (
    <ol className="timeline">
      {events.map((event) => (
        <li key={event.id} className={`timeline-item timeline-${event.tone}`}>
          <span className="timeline-marker" />
          <div>
            <strong>{event.label}</strong>
            <span>{event.detail}</span>
          </div>
        </li>
      ))}
    </ol>
  );
}

export default function App() {
  const [callState, setCallState] = useState("ringing");
  const [callId, setCallId] = useState("");
  const [caseNumber, setCaseNumber] = useState(1);
  const [selectedResponse, setSelectedResponse] = useState("");
  const [transcript, setTranscript] = useState([]);
  const [timeline, setTimeline] = useState([]);
  const [outcomeMessage, setOutcomeMessage] = useState("");
  const [error, setError] = useState("");
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [isBusy, setIsBusy] = useState(false);

  const callDuration = useMemo(() => {
    const minutes = Math.floor(elapsedSeconds / 60);
    const seconds = elapsedSeconds % 60;
    return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
  }, [elapsedSeconds]);

  useEffect(() => {
    const activeStates = ["connected", "waiting_for_response"];
    if (!activeStates.includes(callState)) return undefined;
    const timer = window.setInterval(() => {
      setElapsedSeconds((current) => current + 1);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [callState]);

  function addTimeline(label, detail, tone = "neutral") {
    setTimeline((current) => [
      ...current,
      { id: `${Date.now()}-${current.length}`, label, detail, tone },
    ]);
  }

  async function startCall({ retryOf = null, demoCaseNumber = 1 } = {}) {
    setIsBusy(true);
    setError("");
    setCallState("ringing");
    setSelectedResponse("");
    setOutcomeMessage("");
    setElapsedSeconds(0);
    setCaseNumber(demoCaseNumber);
    try {
      const data = await apiRequest("/api/calls/start", {
        method: "POST",
        body: JSON.stringify({
          caseNumber: demoCaseNumber,
          retryOf,
        }),
      });
      setCallId(data.callId);
      setTranscript(data.transcript);
      setTimeline([
        { id: "queued", label: "Call queued", detail: `Case ${demoCaseNumber}`, tone: "neutral" },
        { id: "ringing", label: "Ringing", detail: "Customer number masked for demo", tone: "ringing" },
      ]);
      return data;
    } catch (requestError) {
      setError(requestError.message);
      return null;
    } finally {
      setIsBusy(false);
    }
  }

  async function answerCall(currentCallId = callId, currentCaseNumber = caseNumber) {
    if (!currentCallId) {
      const started = await startCall({ demoCaseNumber: currentCaseNumber });
      if (!started) return;
      currentCallId = started.callId;
    }

    setIsBusy(true);
    setError("");
    setCallState("connected");
    try {
      const data = await apiRequest(`/api/calls/${currentCallId}/answer`, {
        method: "POST",
        body: JSON.stringify({ caseNumber: currentCaseNumber }),
      });
      setTranscript(data.transcript);
      addTimeline("Call answered", "Agent connected", "success");
      await delay(450);
      setCallState("waiting_for_response");
      addTimeline("Waiting for response", "Press 1, 2, or 3", "neutral");
    } catch (requestError) {
      setError(requestError.message);
      setCallState("ended");
    } finally {
      setIsBusy(false);
    }
  }

  async function submitResponse(
    rawValue = selectedResponse,
    inputType = "keypad",
    currentCallId = callId,
    currentCaseNumber = caseNumber,
  ) {
    if (!currentCallId || (inputType === "keypad" && !rawValue)) return;

    setIsBusy(true);
    setError("");
    try {
      const data = await apiRequest(`/api/calls/${currentCallId}/respond`, {
        method: "POST",
        body: JSON.stringify({
          caseNumber: currentCaseNumber,
          rawValue,
          inputType,
        }),
      });
      setTranscript(data.transcript);
      setCallState(data.state);
      setOutcomeMessage(data.message);
      addTimeline(
        data.outcome === "invalid_input" ? "Invalid key logged" : "Response recorded",
        data.outcome,
        data.outcome === "invalid_input" ? "ended" : "success",
      );
      await delay(1200);
      setCallState("ended");
    } catch (requestError) {
      setError(requestError.message);
      setCallState("ended");
    } finally {
      setIsBusy(false);
    }
  }

  async function runDemoFlow(flow) {
    const started = await startCall({ demoCaseNumber: flow.caseNumber });
    if (!started) return;
    await answerCall(started.callId, flow.caseNumber);
    await delay(500);
    await submitResponse(
      flow.rawValue || "",
      flow.inputType || "keypad",
      started.callId,
      flow.caseNumber,
    );
  }

  function chooseResponse(value) {
    setSelectedResponse(value);
  }

  function retryCall() {
    startCall({ retryOf: callId, demoCaseNumber: caseNumber });
  }

  return (
    <main className="app-shell">
      <section className="intro-panel">
        <div className="eyebrow"><span className="eyebrow-dot" />Voice AI Agent assignment</div>
        <h1>Repair visit<br />call simulator</h1>
        <p>A deterministic phone-call simulation for confirm, cancel, reschedule, invalid key, and no-answer cases.</p>
        <div className="assignment-chips">
          <span>Text simulation</span>
          <span>Hindi + English ready</span>
          <span>Human handoff ready</span>
        </div>
        <div className="demo-flows">
          <span>Scripted demo flows</span>
          {demoFlows.map((flow) => (
            <button
              key={flow.label}
              type="button"
              onClick={() => runDemoFlow(flow)}
              disabled={isBusy}
            >
              {flow.label}
            </button>
          ))}
        </div>
      </section>

      <section className="call-workspace">
        <div className="phone-card">
          <header className="phone-header">
            <div>
              <span className="phone-label">Repair desk</span>
              <h2>Tomorrow's visit</h2>
            </div>
            <StatusBadge state={callState} />
          </header>

          <div className="customer-card">
            <div className="avatar">AK</div>
            <div>
              <strong>Ananya Kapoor</strong>
              <span>+91 ••••• 48210 · 10:30 AM</span>
            </div>
            <span className="call-duration">{callDuration}</span>
          </div>

          {outcomeMessage && (
            <div className={`outcome-banner outcome-${callState}`}>
              {outcomeMessage}
            </div>
          )}

          {error && <div className="error-banner">{error}</div>}

          <div className="call-actions">
            {callState === "ringing" && (
              <button type="button" className="action-primary" onClick={() => answerCall()} disabled={isBusy}>
                ↗ Answer call
              </button>
            )}
            {["connected", "waiting_for_response"].includes(callState) && (
              <>
                <button type="button" className="action-hangup" onClick={() => submitResponse("", "no-answer")} disabled={isBusy}>
                  ⌁ No answer
                </button>
                <button type="button" className="action-secondary" onClick={() => submitResponse("", "no-answer")} disabled={isBusy}>
                  End call
                </button>
              </>
            )}
            {callState === "ended" && (
              <button type="button" className="action-primary" onClick={retryCall} disabled={isBusy}>
                ↻ Retry call
              </button>
            )}
          </div>

          <div className="phone-divider" />
          <div className="keypad-section">
            <div className="section-heading">
              <div><span>Customer response</span><strong>{selectedResponse || "Select a key"}</strong></div>
              <small>1 confirm · 2 cancel · 3 reschedule</small>
            </div>
            <div className="keypad" aria-label="Phone keypad">
              {keypadKeys.map((key) => (
                <button
                  key={key}
                  type="button"
                  className="keypad-key"
                  onClick={() => chooseResponse(key)}
                  disabled={callState !== "waiting_for_response" || isBusy}
                >
                  {key}
                </button>
              ))}
            </div>
            <div className="quick-actions">
              {[["1", "Confirm"], ["2", "Cancel"], ["3", "Reschedule"]].map(([key, label]) => (
                <button key={key} type="button" onClick={() => chooseResponse(key)} disabled={callState !== "waiting_for_response" || isBusy}>
                  {label}
                </button>
              ))}
            </div>
            <button
              type="button"
              className="submit-response"
              onClick={() => submitResponse()}
              disabled={!selectedResponse || callState !== "waiting_for_response" || isBusy}
            >
              Submit response
            </button>
          </div>
        </div>

        <aside className="details-panel">
          <section className="panel-section transcript-section">
            <div className="panel-heading">
              <div><span>Live transcript</span><h2>Conversation</h2></div>
              <span className="live-pill">Live</span>
            </div>
            <div className="transcript" aria-live="polite">
              {transcript.map((entry, index) => (
                <div key={`${entry.createdAt}-${index}`} className={`transcript-entry ${entry.speaker}`}>
                  <span>{entry.speaker === "agent" ? "AI" : entry.speaker}</span>
                  <p>{entry.text}</p>
                </div>
              ))}
            </div>
          </section>
          <section className="panel-section">
            <div className="panel-heading">
              <div><span>Call events</span><h2>Customer timeline</h2></div>
            </div>
            <Timeline events={timeline} />
          </section>
        </aside>
      </section>
    </main>
  );
}
