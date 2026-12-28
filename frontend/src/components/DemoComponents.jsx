const stateLabels = {
  ringing: "Ringing",
  connected: "Connected",
  waiting_for_response: "Waiting for response",
  confirmed: "Confirmed",
  cancelled: "Cancelled",
  reschedule_requested: "Reschedule requested",
  invalid_input: "Invalid input",
  no_answer: "No answer",
  detail_waiting: "Detail follow-up",
  detail_complete: "Details captured",
  human_handoff: "Human handoff",
  cancel: "Cancellation",
  rag_success: "RAG answer",
  rag_miss: "RAG miss",
  ended: "Call ended",
};

function StatusBadge({ state }) {
  return (
    <span className={`status-badge status-${state}`}>
      <span className="status-dot" />
      {stateLabels[state] || state}
    </span>
  );
}

function ModuleHeader({ eyebrow, title, badge }) {
  return (
    <div className="module-header">
      <div>
        <span>{eyebrow}</span>
        <h2>{title}</h2>
      </div>
      {badge && <span className="module-badge">{badge}</span>}
    </div>
  );
}

export function OverviewPanel({
  demoFlows,
  runDemoFlow,
  buildSchedule,
  isBusy,
}) {
  const callingFlows = demoFlows.slice(0, 5);
  const agentFlows = demoFlows.slice(5);

  return (
    <aside className="overview-panel">
      <div className="overview-scroll">
        <header className="overview-header">
          <div className="eyebrow">
            <span className="eyebrow-dot" />
            Voice AI Agent
          </div>
          <h1>Repair support<br />demo</h1>
          <p>
            Run a deterministic customer call, inspect agent output, and review
            the final technician allocation.
          </p>
        </header>

        <section className="scenario-card">
          <span>Live scenario</span>
          <strong>Tomorrow's repair visit</strong>
          <p>Mock customer · 10:30 AM · Refrigerator</p>
        </section>

        <div className="overview-chips">
          <span>Text simulation</span>
          <span>Hindi + English</span>
          <span>Human handoff</span>
        </div>

        <section className="flow-module">
          <div className="flow-module-heading">
            <span>Calling cases</span>
            <small>Start from a clean call</small>
          </div>
          <div className="flow-grid">
            {callingFlows.map((flow) => (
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

        <section className="flow-module">
          <div className="flow-module-heading">
            <span>Agent cases</span>
            <small>Detail, RAG, and handoff</small>
          </div>
          <div className="flow-grid">
            {agentFlows.map((flow) => (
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

        <button
          type="button"
          className="schedule-button"
          onClick={buildSchedule}
          disabled={isBusy}
        >
          Build final schedule
        </button>
      </div>
    </aside>
  );
}

export function PhoneSimulator({
  callState,
  callDuration,
  outcomeMessage,
  error,
  isBusy,
  selectedResponse,
  keypadKeys,
  answerCall,
  submitResponse,
  submitDetail,
  detailText,
  chooseResponse,
  retryCall,
}) {
  return (
    <section className="phone-column">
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

        <div className="phone-message-region">
          {outcomeMessage && (
            <div className={`outcome-banner outcome-${callState}`}>
              {outcomeMessage}
            </div>
          )}
          {error && <div className="error-banner">{error}</div>}
        </div>

        <div className="call-actions">
          {callState === "ringing" && (
            <button
              type="button"
              className="action-primary"
              onClick={() => answerCall()}
              disabled={isBusy}
            >
              ↗ Answer call
            </button>
          )}
          {["connected", "waiting_for_response"].includes(callState) && (
            <>
              <button
                type="button"
                className="action-hangup"
                onClick={() => submitResponse("", "no-answer")}
                disabled={isBusy}
              >
                ⌁ No answer
              </button>
              <button
                type="button"
                className="action-secondary"
                onClick={() => submitResponse("", "no-answer")}
                disabled={isBusy}
              >
                End call
              </button>
            </>
          )}
          {callState === "detail_waiting" && (
            <button
              type="button"
              className="action-secondary"
              onClick={() => submitDetail()}
              disabled={isBusy || !detailText.trim()}
            >
              Submit details
            </button>
          )}
          {["ended", "detail_complete", "human_handoff", "cancel"].includes(
            callState,
          ) && (
            <button
              type="button"
              className="action-primary"
              onClick={retryCall}
              disabled={isBusy}
            >
              ↻ Retry call
            </button>
          )}
        </div>

        <div className="phone-divider" />

        <div className="keypad-section">
          <div className="section-heading">
            <div>
              <span>Customer response</span>
              <strong>{selectedResponse || "Select a key"}</strong>
            </div>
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
            {[
              ["1", "Confirm"],
              ["2", "Cancel"],
              ["3", "Reschedule"],
            ].map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => chooseResponse(key)}
                disabled={callState !== "waiting_for_response" || isBusy}
              >
                {label}
              </button>
            ))}
          </div>

          <button
            type="button"
            className="submit-response"
            onClick={() => submitResponse()}
            disabled={
              !selectedResponse ||
              callState !== "waiting_for_response" ||
              isBusy
            }
          >
            Submit response
          </button>
        </div>
      </div>
    </section>
  );
}

function DetailPanel({
  detailQuestions,
  detailMessage,
  detailText,
  setDetailText,
  detailInputType,
  setDetailInputType,
  submitDetail,
  extractedDetails,
  isBusy,
}) {
  if (!detailQuestions.length) return null;

  return (
    <section className="output-module detail-module">
      <ModuleHeader eyebrow="Detail agent" title="Follow-up questions" />
      <div className="module-scroll detail-scroll">
        <ol className="detail-questions">
          {detailQuestions.map((question) => (
            <li key={question}>{question}</li>
          ))}
        </ol>
        {detailMessage && <p className="detail-message">{detailMessage}</p>}
        <textarea
          value={detailText}
          onChange={(event) => setDetailText(event.target.value)}
          placeholder="Example: Fridge is not cooling, near City Hospital, after 3 pm"
        />
        <select
          value={detailInputType}
          onChange={(event) => setDetailInputType(event.target.value)}
        >
          <option value="text">Text</option>
          <option value="speech">Speech-like text</option>
        </select>
        <button
          type="button"
          onClick={() => submitDetail()}
          disabled={isBusy || !detailText.trim()}
        >
          Extract structured details
        </button>

        {extractedDetails && (
          <div className="extracted-result">
            <strong>Extracted JSON</strong>
            <dl>
              <dt>Appliance problem</dt>
              <dd>{extractedDetails.applianceProblem}</dd>
              <dt>Address landmark</dt>
              <dd>{extractedDetails.addressLandmark}</dd>
              <dt>Preferred time</dt>
              <dd>{extractedDetails.preferredTimeSlot}</dd>
              <dt>Language</dt>
              <dd>{extractedDetails.language}</dd>
              <dt>Confidence</dt>
              <dd>{extractedDetails.confidence}</dd>
              <dt>Missing fields</dt>
              <dd>{extractedDetails.missingFields.join(", ") || "None"}</dd>
              <dt>Uncertain fields</dt>
              <dd>{extractedDetails.uncertainFields.join(", ") || "None"}</dd>
              <dt>Route</dt>
              <dd>{extractedDetails.route}</dd>
            </dl>
          </div>
        )}
      </div>
    </section>
  );
}

function RagPanel({
  ragQuestion,
  setRagQuestion,
  askRag,
  ragAnswer,
  callId,
  isBusy,
}) {
  return (
    <section className="output-module rag-module">
      <ModuleHeader eyebrow="RAG knowledge" title="Ask a known question" />
      <div className="rag-controls">
        <input
          value={ragQuestion}
          onChange={(event) => setRagQuestion(event.target.value)}
          placeholder="Ask about a known price or FAQ"
        />
        <button
          type="button"
          onClick={() => askRag()}
          disabled={isBusy || !callId || !ragQuestion.trim()}
        >
          Ask agent
        </button>
      </div>
      {ragAnswer && (
        <div className="module-scroll rag-output-scroll">
          <div
            className={`rag-answer ${
              ragAnswer.handoffRequired ? "rag-miss" : "rag-success"
            }`}
          >
            <strong>
              {ragAnswer.handoffRequired
                ? "Human handoff"
                : "Knowledge-base answer"}
            </strong>
            <p>{ragAnswer.answer}</p>
            {ragAnswer.source && <small>Source: {ragAnswer.source}</small>}
          </div>
        </div>
      )}
    </section>
  );
}

function TranscriptPanel({ transcript }) {
  const transcriptRef = useRef(null);

  useEffect(() => {
    const container = transcriptRef.current;
    if (container) {
      container.scrollTop = container.scrollHeight;
    }
  }, [transcript]);

  return (
    <section className="output-module transcript-module">
      <ModuleHeader eyebrow="Live transcript" title="Conversation" badge="Live" />
      <div
        ref={transcriptRef}
        className="module-scroll transcript-scroll"
        aria-live="polite"
      >
        {transcript.map((entry, index) => (
          <div
            key={`${entry.createdAt}-${index}`}
            className={`transcript-entry ${entry.speaker}`}
          >
            <span>{entry.speaker === "agent" ? "AI" : entry.speaker}</span>
            <p>{entry.text}</p>
          </div>
        ))}
      </div>
    </section>
  );
}

function TimelinePanel({ timeline }) {
  return (
    <section className="output-module timeline-module">
      <ModuleHeader eyebrow="Call events" title="Customer timeline" />
      <div className="module-scroll timeline-scroll">
        <ol className="timeline">
          {timeline.map((event) => (
            <li
              key={event.id}
              className={`timeline-item timeline-${event.tone}`}
            >
              <span className="timeline-marker" />
              <div>
                <strong>{event.label}</strong>
                <span>{event.detail}</span>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

function formatSlot(value) {
  return new Date(value).toLocaleString("en-IN", {
    weekday: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function SchedulePanel({ scheduleResult }) {
  if (!scheduleResult) return null;

  return (
    <section className="output-module schedule-module">
      <ModuleHeader
        eyebrow="Decision agent"
        title="Tomorrow's technician schedule"
        badge={scheduleResult.runId}
      />
      <div className="module-scroll schedule-scroll">
        <div className="schedule-summary">
          {Object.entries(scheduleResult.summary).map(([label, value]) => (
            <div key={label}>
              <strong>{value}</strong>
              <span>{label.replaceAll("_", " ")}</span>
            </div>
          ))}
        </div>

        <div className="schedule-content">
          <div>
            <h3>Customer decisions</h3>
            <div className="decision-list">
              {scheduleResult.decisions.map((decision) => (
                <article
                  key={decision.visitId}
                  className={`decision-card decision-${decision.outcome}`}
                >
                  <div>
                    <strong>{decision.customerName}</strong>
                    <span>{decision.visitId}</span>
                  </div>
                  <b>{decision.outcome.replaceAll("_", " ")}</b>
                  <p>{decision.reason}</p>
                </article>
              ))}
            </div>
          </div>

          <div>
            <h3>Final technician allocation</h3>
            <div className="allocation-table">
              <div className="allocation-row allocation-header">
                <span>Slot</span>
                <span>Technician</span>
                <span>Customer</span>
                <span>Status</span>
              </div>
              {scheduleResult.schedule.map((row) => (
                <div
                  key={`${row.sourceId}-${row.slot}`}
                  className="allocation-row"
                >
                  <span>{formatSlot(row.slot)}</span>
                  <span>{row.technicianName}</span>
                  <span>{row.customerName}</span>
                  <b className={`allocation-status status-${row.status}`}>
                    {row.status.replaceAll("_", " ")}
                  </b>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

export function RightWorkspace(props) {
  return (
    <aside className="right-workspace">
      <div className="right-workspace-header">
        <div>
          <span>Agent workspace</span>
          <h2>Live outputs</h2>
        </div>
        <span className="workspace-live">Live</span>
      </div>
      <div className="right-scroll">
        <DetailPanel {...props} />
        <RagPanel {...props} />
        <TranscriptPanel transcript={props.transcript} />
        <TimelinePanel timeline={props.timeline} />
        <SchedulePanel scheduleResult={props.scheduleResult} />
      </div>
    </aside>
  );
}
import { useEffect, useRef } from "react";

