// TypeScript types that mirror server/app/schemas.py

export interface ConfigResponse {
  mode: "free" | "sarvam";
  tts: "browser" | "sarvam";
  llm: boolean;
  lexicon_size: number;
  translate: boolean;
}

export interface HealthResponse {
  ok: boolean;
}

export interface CreateSessionResponse {
  id: number;
  token_no: number;
}

export interface MatchResult {
  phrase_id: string;
  patient_words: string;
  span: [number, number];
  label_en: string;
  needs_follow_up: boolean;
  verified: boolean;
}

export interface FollowUpQuestion {
  id: number;
  question_hi: string;
  options: Array<{ code: string; label_hi: string; icon: string }>;
}

export interface TurnResult {
  matches: MatchResult[];
  follow_up: FollowUpQuestion | null;
  alert: { level: string; alert_en: string; alert_hi: string } | null;
  medicine_request: boolean;
  say_hi: string;
  triage: "green" | "amber" | "red";
}

export interface FinishResponse {
  token_no: number;
  say_hi: string;
}

export type VisitStatus = "intake" | "follow_up" | "waiting" | "in_consult" | "done" | "seen";

export interface QueueEntry {
  id: number;
  token_no: number;
  name: string | null;
  age: number | null;
  sex: string | null;
  triage: "green" | "amber" | "red";
  status: VisitStatus;
  chief_complaint_en: string;
  symptoms_en: string[];
  waiting_min: number;
  alerts: Array<{ level: string; alert_en: string }>;
  doctor_name: string | null;
  awaiting_answer: boolean;
  closed_at: string | null;
}

export interface DoctorStats {
  speaking: number;
  waiting: number;
  in_consult: number;
  urgent: number;
  done_today: number;
}

// ── Doctor accounts ───────────────────────────────────────────────────────────

export interface Doctor {
  id: number;
  name: string;
  email: string;
  specialty: string;
  clinic: string;
  reg_no: string;
}

export interface AuthResponse {
  token: string;
  doctor: Doctor;
}

// ── Consult questions ─────────────────────────────────────────────────────────

export interface QuestionOption {
  code: string;
  label_hi: string;
  label_en: string;
  icon: string;
}

export interface QuestionTemplate {
  id: string;
  group: string;
  en: string;
  hi: string;
  kind: "yes_no" | "choice" | "free";
  options: QuestionOption[];
}

export interface ConsultQuestion {
  id: number;
  text_en: string;
  text_hi: string;
  kind: "yes_no" | "choice" | "free";
  options: QuestionOption[];
  answer_text: string | null;
  answer_code: string | null;
  answer_en: string | null;
  asked_at: string;
  answered_at: string | null;
}

export interface AdviceItem {
  code: string;
  en: string;
  hi: string;
}

export interface RxLine {
  medicine: string;
  strength: string;
  form: string;
  dose_count: string;
  frequency: string;
  timing: string;
  timing_hi: string;
  duration_en: string;
  duration_hi: string;
  slots: { morning: boolean; afternoon: boolean; night: boolean };
  explain_hi: string;
}

export interface Prescription {
  items: RxLine[];
  advice: AdviceItem[];
  follow_up_days: number | null;
  follow_up_hi: string;
  notes_en: string;
  explanation_hi: string;
  approved_at: string | null;
  doctor: Doctor | null;
}

export interface PatientState {
  id: number;
  token_no: number;
  name: string | null;
  age: number | null;
  sex: string | null;
  status: VisitStatus;
  triage: "green" | "amber" | "red";
  queue_ahead: number;
  doctor: Doctor | null;
  question: ConsultQuestion | null;
  prescription: Prescription | null;
  symptoms: Array<{ patient_words: string; label_en: string }>;
}

export interface FindingOut {
  id: number;
  label_en: string;
  patient_words: string;
  duration: string | null;
  pattern: string | null;
  follow_up_answer: string | null;
  verified: boolean;
}

export interface History {
  session: {
    id: number;
    token_no: number;
    name: string | null;
    age: number | null;
    sex: string | null;
    triage: "green" | "amber" | "red";
    status: VisitStatus;
    doctor_name: string | null;
    submitted_at: string | null;
  };
  questions: ConsultQuestion[];
  prescription: Prescription | null;
  alerts: Array<{ level: string; alert_en: string; trigger_words: string }>;
  chief_complaint_en: string;
  findings: FindingOut[];
  not_understood: Array<{ text: string; english_gist: string | null }>;
  asked_for_medicine: boolean;
  transcript: Array<{ at: string; text: string; source: string }>;
}

// ── Prescription / Explain-back (P1) ─────────────────────────────────────────

export interface RxItem {
  medicine: string;
  strength: string;
  dose_count: string;
  form: string;
  frequency: string;
  timing: string;
  duration_days: number | null;
  duration_weeks: number | null;
  parse_error: boolean;
  original_line: string;
}

export interface RxParseResponse {
  items: RxItem[];
  explanation_hi: string;
}

export interface RxApproveRequest {
  items: RxItem[];
  explanation_hi?: string;
  advice_codes: string[];
  follow_up_days: number | null;
  notes_en: string;
}

export interface RxApproveResponse {
  approved_at: string;
}

export type RxPollResponse = Prescription;

// ── Evaluation (P1) ───────────────────────────────────────────────────────────

export interface EvalRow {
  id: string;
  sentence: string;
  expected_codes: string[];
  lakshan_setu_found: string[];
  plain_translation: string;
  plain_correct: boolean;
  correct: boolean;
}

export interface EvalSummary {
  total: number;
  lakshan_setu_correct: number;
  lakshan_setu_accuracy: number;
  plain_translation_correct: number;
  plain_translation_accuracy: number;
}

export interface EvalResult {
  generated_at: string;
  summary: EvalSummary;
  rows: EvalRow[];
}
