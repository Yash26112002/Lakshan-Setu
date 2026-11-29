// TypeScript types that mirror server/app/schemas.py

/** The language a patient picks at the start. */
export type PatientLang = "hi" | "hr" | "pa" | "mr";

export interface ConfigResponse {
  /** A Sarvam key is set on the server: speech and translation work. */
  voice: boolean;
  lexicon_size: number;
  translate: boolean;
  /** SMTP is set up: sign-up codes are emailed. */
  email: boolean;
  /** No SMTP and not production: sign-up codes are printed in the server log instead. */
  dev_email_log: boolean;
}

export interface HealthResponse {
  ok: boolean;
}

export interface CreateSessionResponse {
  id: number;
  token_no: number;
  language: PatientLang;
  /** The secret for this visit, given once. Keep it with the visit. */
  visit_token: string;
}

export interface MatchResult {
  phrase_id: string;
  patient_words: string;
  span: [number, number];
  label_en: string;
  ambiguous: boolean;
  /** The patient said they do not have it ("no fever"). */
  negated: boolean;
  may_mean: string[];
  verified: boolean;
}

export interface TurnResult {
  matches: MatchResult[];
  medicine_request: boolean;
  /** The app's short reply, written in the patient's language. */
  say: string;
  /** The patient said they are done: the visit was already sent to the doctor. */
  finished: boolean;
}

export interface FinishResponse {
  token_no: number;
  say: string;
}

export type VisitStatus = "intake" | "waiting" | "in_consult" | "done" | "seen";

export interface QueueEntry {
  id: number;
  token_no: number;
  name: string | null;
  age: number | null;
  sex: string | null;
  language: PatientLang;
  status: VisitStatus;
  chief_complaint_en: string;
  symptoms_en: string[];
  waiting_min: number;
  submitted_at: string | null;
  created_at: string | null;
  doctor_name: string | null;
  awaiting_answer: boolean;
  closed_at: string | null;
}

export interface DoctorStats {
  speaking: number;
  waiting: number;
  in_consult: number;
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
  /** Punjabi label; empty on old rows. */
  label_pa?: string;
  /** Marathi label; empty on old rows. */
  label_mr?: string;
  label_en: string;
  icon: string;
}

export interface QuestionTemplate {
  id: string;
  group: string;
  en: string;
  hi: string;
  pa: string;
  mr: string;
  kind: "yes_no" | "choice" | "free";
  options: QuestionOption[];
}

export interface ConsultQuestion {
  id: number;
  text_en: string;
  text_hi: string;
  /** Filled for Punjabi patients; empty means show the Hindi text. */
  text_pa: string;
  /** Filled for Marathi patients; empty means show the Hindi text. */
  text_mr: string;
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
  /** Punjabi; empty when the doctor wrote custom advice and there was no translation. */
  pa?: string;
  /** Marathi; empty when custom advice had no translation. */
  mr?: string;
}

export interface RxLine {
  medicine: string;
  strength: string;
  form: string;
  dose_count: string;
  frequency: string;
  timing: string;
  timing_hi: string;
  timing_pa: string;
  timing_mr: string;
  duration_en: string;
  duration_hi: string;
  duration_pa: string;
  duration_mr: string;
  slots: { morning: boolean; afternoon: boolean; night: boolean };
  explain_hi: string;
  explain_pa: string;
  explain_mr: string;
}

export interface Prescription {
  items: RxLine[];
  advice: AdviceItem[];
  follow_up_days: number | null;
  follow_up_hi: string;
  follow_up_pa: string;
  follow_up_mr: string;
  notes_en: string;
  explanation_hi: string;
  explanation_pa: string;
  explanation_mr: string;
  approved_at: string | null;
  doctor: Doctor | null;
}

export interface PatientState {
  id: number;
  token_no: number;
  name: string | null;
  age: number | null;
  sex: string | null;
  language: PatientLang;
  status: VisitStatus;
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
  severity: string | null;
  ambiguous: boolean;
  /** The patient denied it: shown as "Denies: fever", never as a symptom. */
  negated: boolean;
  /** What an unclear word could also mean. Information for the doctor only. */
  may_mean: string[];
  verified: boolean;
}

export interface History {
  session: {
    id: number;
    token_no: number;
    name: string | null;
    age: number | null;
    sex: string | null;
    language: PatientLang;
    status: VisitStatus;
    doctor_name: string | null;
    submitted_at: string | null;
  };
  questions: ConsultQuestion[];
  prescription: Prescription | null;
  chief_complaint_en: string;
  findings: FindingOut[];
  asked_for_medicine: boolean;
  transcript: Array<{ at: string; text: string; source: string; english_gist: string | null }>;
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

// ── Evaluation ────────────────────────────────────────────────────────────────

export interface EvalFailure {
  id: string | null;
  sentence: string;
  expected: string[];
  denied: string[];
  found: string[];
  found_denied: string[];
  missed: string[];
  extra: string[];
}

export interface EvalScore {
  rows: number;
  items: number;
  found: number;
  recall: number | null;
  false_positives: number;
  failing: EvalFailure[];
}

export type EvalLanguage = "hi" | "hr" | "pa" | "mr";

/** Ordinary sentences with no symptom: any match is a false symptom. */
export interface EvalEveryday {
  rows: number;
  false_symptoms: number;
  false_per_100: number | null;
  failing: EvalFailure[];
}

export interface EvalLanguageResult {
  everyday: EvalEveryday;
  filler: EvalScore;
  speech: EvalScore;
  dataset: EvalScore | null;
  negatives: EvalScore;
}

/** The first 30 Haryanvi sentences, compared with plain machine translation. */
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
  languages: Record<EvalLanguage, EvalLanguageResult>;
  summary: EvalSummary;
  rows: EvalRow[];
}
