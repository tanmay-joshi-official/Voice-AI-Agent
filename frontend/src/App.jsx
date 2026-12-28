"use client";

import { useEffect, useMemo, useState } from "react";
import {
  OverviewPanel,
  PhoneSimulator,
  RightWorkspace,
} from "./components/DemoComponents.jsx";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:3001";
const keypadKeys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "0", "#"];
const demoFlows = [
  { label: "Confirm", caseNumber: 1, rawValue: "1" },
  { label: "Cancel", caseNumber: 2, rawValue: "2" },
  { label: "Reschedule", caseNumber: 3, rawValue: "3" },
  { label: "Wrong key", caseNumber: 4, rawValue: "7" },
  { label: "No answer", caseNumber: 5, inputType: "no-answer" },
  {
    label: "Confirm + details",
    caseNumber: 1,
    rawValue: "1",
    detailText: "Fridge is not cooling, near City Hospital, after 3 pm",
  },
  {
    label: "Vague time",
    caseNumber: 3,
    rawValue: "3",
    detailText: "Come sometime after lunch, maybe",
  },
  {
    label: "Cancellation detail",
    caseNumber: 1,
    rawValue: "1",
    detailText: "Actually, I will not be home",
  },
  {
    label: "RAG success",
    caseNumber: 1,
    rawValue: "1",
    ragQuestion: "How much does an air conditioner inspection cost?",
  },
  {
    label: "RAG miss",
    caseNumber: 1,
    rawValue: "1",
    ragQuestion: "How much will the repair cost?",
  },
];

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
  const [detailQuestions, setDetailQuestions] = useState([]);
  const [detailText, setDetailText] = useState("");
  const [detailInputType, setDetailInputType] = useState("text");
  const [extractedDetails, setExtractedDetails] = useState(null);
  const [detailMessage, setDetailMessage] = useState("");
  const [ragQuestion, setRagQuestion] = useState("");
  const [ragAnswer, setRagAnswer] = useState(null);
  const [scheduleResult, setScheduleResult] = useState(null);

  const callDuration = useMemo(() => {
    const minutes = Math.floor(elapsedSeconds / 60);
    const seconds = elapsedSeconds % 60;
    return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
  }, [elapsedSeconds]);

  useEffect(() => {
    const activeStates = ["connected", "waiting_for_response", "detail_waiting"];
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
    setDetailQuestions([]);
    setDetailText("");
    setExtractedDetails(null);
    setDetailMessage("");
    setRagAnswer(null);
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
        {
          id: "queued",
          label: "Call queued",
          detail: `Case ${demoCaseNumber}`,
          tone: "neutral",
        },
        {
          id: "ringing",
          label: "Ringing",
          detail: "Customer number masked for demo",
          tone: "ringing",
        },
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
        data.outcome === "invalid_input"
          ? "Invalid key logged"
          : "Response recorded",
        data.outcome,
        data.outcome === "invalid_input" ? "ended" : "success",
      );
      if (["confirmed", "reschedule_requested"].includes(data.outcome)) {
        await startDetail(currentCallId, currentCaseNumber);
      } else {
        await delay(1200);
        setCallState("ended");
      }
      return data;
    } catch (requestError) {
      setError(requestError.message);
      setCallState("ended");
      return null;
    } finally {
      setIsBusy(false);
    }
  }

  async function startDetail(
    currentCallId = callId,
    currentCaseNumber = caseNumber,
  ) {
    if (!currentCallId) return null;
    setIsBusy(true);
    setError("");
    try {
      const data = await apiRequest(
        `/api/calls/${currentCallId}/detail/start`,
        {
          method: "POST",
          body: JSON.stringify({ caseNumber: currentCaseNumber }),
        },
      );
      setCallState("detail_waiting");
      setDetailQuestions(data.questions);
      setTranscript(data.transcript);
      setDetailMessage("Answer the follow-up questions in Hindi or English.");
      addTimeline(
        "Detail agent started",
        "Collecting structured details",
        "success",
      );
      return data;
    } catch (requestError) {
      setError(requestError.message);
      return null;
    } finally {
      setIsBusy(false);
    }
  }

  async function submitDetail(
    text = detailText,
    currentCallId = callId,
    currentCaseNumber = caseNumber,
  ) {
    if (!text.trim() || !currentCallId) return null;
    setIsBusy(true);
    setError("");
    try {
      const data = await apiRequest(
        `/api/calls/${currentCallId}/detail/extract`,
        {
          method: "POST",
          body: JSON.stringify({
            caseNumber: currentCaseNumber,
            text,
            inputType: detailInputType,
          }),
        },
      );
      setTranscript(data.transcript);
      setExtractedDetails(data.details);
      setDetailMessage(data.message);
      setCallState(data.state);
      setOutcomeMessage(data.message);
      addTimeline(
        data.details.cancelled ? "Cancellation detected" : "Details extracted",
        data.state,
        data.details.handoffRequired ? "ended" : "success",
      );
      return data;
    } catch (requestError) {
      setError(requestError.message);
      return null;
    } finally {
      setIsBusy(false);
    }
  }

  async function askRag(
    question = ragQuestion,
    currentCallId = callId,
    currentCaseNumber = caseNumber,
  ) {
    if (!question.trim() || !currentCallId) return null;
    setIsBusy(true);
    setError("");
    try {
      const data = await apiRequest(`/api/calls/${currentCallId}/rag`, {
        method: "POST",
        body: JSON.stringify({
          caseNumber: currentCaseNumber,
          question,
        }),
      });
      setTranscript(data.transcript);
      setRagAnswer(data);
      addTimeline(
        data.handoffRequired
          ? "RAG miss routed to human"
          : "RAG answer found",
        data.state,
        data.handoffRequired ? "ended" : "success",
      );
      return data;
    } catch (requestError) {
      setError(requestError.message);
      return null;
    } finally {
      setIsBusy(false);
    }
  }

  async function buildSchedule() {
    setIsBusy(true);
    setError("");
    try {
      const data = await apiRequest("/api/schedule/build", {
        method: "POST",
        body: JSON.stringify({ caseNumber: 1 }),
      });
      setScheduleResult(data);
      addTimeline(
        "Decision agent completed",
        `${data.summary.human_handoff} human handoffs`,
        data.summary.human_handoff ? "ended" : "success",
      );
      return data;
    } catch (requestError) {
      setError(requestError.message);
      return null;
    } finally {
      setIsBusy(false);
    }
  }

  async function runDemoFlow(flow) {
    const started = await startCall({ demoCaseNumber: flow.caseNumber });
    if (!started) return;
    await answerCall(started.callId, flow.caseNumber);
    await delay(500);
    const response = await submitResponse(
      flow.rawValue || "",
      flow.inputType || "keypad",
      started.callId,
      flow.caseNumber,
    );
    if (!response) return;
    if (flow.detailText) {
      await submitDetail(flow.detailText, started.callId, flow.caseNumber);
    }
    if (flow.ragQuestion) {
      await askRag(flow.ragQuestion, started.callId, flow.caseNumber);
    }
  }

  function chooseResponse(value) {
    setSelectedResponse(value);
  }

  function retryCall() {
    startCall({ retryOf: callId, demoCaseNumber: caseNumber });
  }

  return (
    <main className="demo-shell">
      <OverviewPanel
        demoFlows={demoFlows}
        runDemoFlow={runDemoFlow}
        buildSchedule={buildSchedule}
        isBusy={isBusy}
      />

      <PhoneSimulator
        callState={callState}
        callDuration={callDuration}
        outcomeMessage={outcomeMessage}
        error={error}
        isBusy={isBusy}
        selectedResponse={selectedResponse}
        keypadKeys={keypadKeys}
        answerCall={answerCall}
        submitResponse={submitResponse}
        submitDetail={submitDetail}
        detailText={detailText}
        chooseResponse={chooseResponse}
        retryCall={retryCall}
      />

      <RightWorkspace
        detailQuestions={detailQuestions}
        detailMessage={detailMessage}
        detailText={detailText}
        setDetailText={setDetailText}
        detailInputType={detailInputType}
        setDetailInputType={setDetailInputType}
        submitDetail={submitDetail}
        extractedDetails={extractedDetails}
        ragQuestion={ragQuestion}
        setRagQuestion={setRagQuestion}
        askRag={askRag}
        ragAnswer={ragAnswer}
        callId={callId}
        isBusy={isBusy}
        transcript={transcript}
        timeline={timeline}
        scheduleResult={scheduleResult}
      />
    </main>
  );
}
