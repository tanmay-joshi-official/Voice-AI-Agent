/**
 * @typedef {"confirm" | "cancel" | "reschedule" | "no-answer" | "wrong-key"} CallResponseType
 * @typedef {"confirm" | "cancel" | "reschedule" | "unclear" | "urgent"} DecisionType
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
 *   status: "available" | "booked" | "blocked"
 * }} ScheduleRow
 */

export const coreModelNames = [
  "CallResponse",
  "ExtractedDetails",
  "DecisionHandoff",
  "ScheduleRow",
];

