"use client";

import { useMemo, useState } from "react";

const keypadKeys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "0", "#"];

const initialTranscript = [
  {
    id: 1,
    speaker: "agent",
    text: "Hello, this is the repair desk calling about tomorrow's visit.",
  },
  {
    id: 2,
    speaker: "agent",
    text: "Press 1 to confirm, 2 to cancel, or 3 to reschedule.",
  },
];

const initialTimeline = [
  { id: 1, label: "Call queued", detail: "Tomorrow's 10:30 AM visit", tone: "neutral" },
  { id: 2, label: "Ringing", detail: "Customer number masked for demo", tone: "ringing" },
];

function StatusBadge({ state }) {
  const labels = {
    ringing: "Ringing",
    "in-call": "In call",
    ended: "Call ended",
  };

  return (
    <span className={`status-badge status-${state}`}>
      <span className="status-dot" />
      {labels[state]}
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
  const [selectedResponse, setSelectedResponse] = useState("");
  const [transcript, setTranscript] = useState(initialTranscript);
  const [timeline, setTimeline] = useState(initialTimeline);

  const callDuration = useMemo(() => {
    if (callState === "ringing") return "Waiting";
    if (callState === "ended") return "00:42";
    return "00:18";
  }, [callState]);

  function addTimeline(label, detail, tone = "neutral") {
    setTimeline((current) => [
      ...current,
      { id: Date.now(), label, detail, tone },
    ]);
  }

  function answerCall() {
    setCallState("in-call");
    addTimeline("Call answered", "Agent is speaking", "success");
  }

  function hangUp() {
    setCallState("ended");
    addTimeline("Call ended", "Response saved for later processing", "ended");
  }

  function retryCall() {
    setCallState("ringing");
    setSelectedResponse("");
    addTimeline("Retry queued", "A new simulated call attempt", "ringing");
  }

  function chooseResponse(value) {
    setSelectedResponse(value);
    setTranscript((current) => [
      ...current,
      {
        id: Date.now(),
        speaker: "customer",
        text: `Customer chose ${value}.`,
      },
    ]);
  }

  function submitResponse() {
    if (!selectedResponse) return;

    setTranscript((current) => [
      ...current,
      {
        id: Date.now(),
        speaker: "agent",
        text: `Response ${selectedResponse} recorded. TODO: connect to the agent service.`,
      },
    ]);
    addTimeline("Response submitted", `Key ${selectedResponse} captured`, "success");
  }

  return (
    <main className="app-shell">
      <section className="intro-panel">
        <div className="eyebrow"><span className="eyebrow-dot" />Voice AI Agent assignment</div>
        <h1>Repair visit<br />call simulator</h1>
        <p>A realistic phone-call shell for confirming visits, collecting details, and routing unclear cases to a human.</p>
        <div className="assignment-chips">
          <span>Text simulation</span>
          <span>Hindi + English</span>
          <span>Human handoff</span>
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

          <div className="call-actions">
            {callState === "ringing" && (
              <button type="button" className="action-primary" onClick={answerCall}>↗ Answer call</button>
            )}
            {callState === "in-call" && (
              <button type="button" className="action-hangup" onClick={hangUp}>⌁ Hang up</button>
            )}
            {callState === "ended" && (
              <button type="button" className="action-primary" onClick={retryCall}>↻ Retry call</button>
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
                  disabled={callState !== "in-call"}
                >
                  {key}
                </button>
              ))}
            </div>
            <div className="quick-actions">
              {[["1", "Confirm"], ["2", "Cancel"], ["3", "Reschedule"]].map(([key, label]) => (
                <button key={key} type="button" onClick={() => chooseResponse(key)} disabled={callState !== "in-call"}>
                  {label}
                </button>
              ))}
            </div>
            <button
              type="button"
              className="submit-response"
              onClick={submitResponse}
              disabled={!selectedResponse || callState !== "in-call"}
            >
              Submit response
            </button>
          </div>
        </div>

        <aside className="details-panel">
          <section className="panel-section transcript-section">
            <div className="panel-heading">
              <div><span>Live transcript</span><h2>Conversation</h2></div>
              <span className="live-pill">Demo</span>
            </div>
            <div className="transcript" aria-live="polite">
              {transcript.map((entry) => (
                <div key={entry.id} className={`transcript-entry ${entry.speaker}`}>
                  <span>{entry.speaker === "agent" ? "AI" : "Customer"}</span>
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

