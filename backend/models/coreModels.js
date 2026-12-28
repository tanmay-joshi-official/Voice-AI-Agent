/**
 * @typedef {"confirm" | "cancel" | "reschedule" | "no-answer" | "wrong-key"} CallResponseType
 * @typedef {"confirmed" | "cancelled" | "rescheduled" | "unclear" | "urgent" | "rag_miss" | "opt_out"} DecisionType
 *
 * @typedef {{
 *   callId: string,
 *   visitId: string,
 *   responseType: CallResponseType,
 *   rawValue: string,
 *   receivedAt: string,
 *   source: "keypad" | "speech" | "text"
 * }} CallResponse
 *
 * @typedef {{
 *   applianceProblem: string,
 *   addressLandmark: string,
 *   preferredTimeSlot: string,
 *   language: "en" | "hi" | "mixed",
 *   confidence: number,
 *   uncertainFields: Array<"applianceProblem" | "addressLandmark" | "preferredTimeSlot">,
 *   missingFields: Array<"applianceProblem" | "addressLandmark" | "preferredTimeSlot">,
 *   route: "detail_complete" | "human_handoff" | "cancel",
 *   handoffRequired: boolean,
 *   cancelled: boolean,
 *   inputType?: "text" | "speech"
 * }} ExtractedDetails
 *
 * @typedef {{
 *   decision: DecisionType,
 *   visitId: string,
 *   technicianId: string | null,
 *   slot: string | null,
 *   reason: string,
 *   handoffRequired: boolean
 * }} DecisionHandoff
 *
 * @typedef {{
 *   technicianId: string,
 *   technicianName: string,
 *   slot: string,
 *   visitId: string | null,
 *   status: "available" | "booked" | "blocked" | "cancelled" | "opt_out"
 * }} ScheduleRow
 */

export const coreModelNames = [
  "CallResponse",
  "ExtractedDetails",
  "DecisionHandoff",
  "ScheduleRow",
];

