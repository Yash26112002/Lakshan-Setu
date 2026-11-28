import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, ArrowLeft, CheckCircle2, Clock, Download, Loader2, MessageCircleQuestion, Pill, XCircle } from "lucide-react";
import { AskPanel } from "@/components/doctor/AskPanel";
import { DoctorShell } from "@/components/doctor/DoctorShell";
import { PrescribePanel } from "@/components/doctor/PrescribePanel";
import { StatusPill, UrgentStamp, demographics } from "@/components/doctor/StatusPill";
import { PatientQuote } from "@/components/PatientQuote";
import { SymptomTable } from "@/components/SymptomTable";
import { TranscriptPanel } from "@/components/TranscriptPanel";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type { ConsultQuestion, FindingOut, History, Prescription, QueueEntry } from "@/lib/types";
import { cn } from "@/lib/utils";

function time(iso: string): string {
  return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function Card({ title, children, className }: { title?: string; children: React.ReactNode; className?: string }) {
  return (
    <section className={cn("rounded-[20px] border border-line bg-paper p-5", className)}>
      {title && <h2 className="mb-3 text-[15px] font-semibold text-ink-muted">{title}</h2>}
      {children}
    </section>
  );
}

function Conversation({ questions }: { questions: ConsultQuestion[] }) {
  return (
    <ol className="flex flex-col gap-4">
      {questions.map((q) => (
        <li key={q.id} className="grid grid-cols-[28px_1fr] gap-3">
          <MessageCircleQuestion className="mt-0.5 h-5 w-5 text-stamp" aria-hidden="true" />
          <div>
            <p className="text-[16px] font-semibold text-ink">
              {q.text_en || <span lang="hi">{q.text_hi}</span>}
              <span className="ml-2 text-[13px] font-normal text-ink-faint">{time(q.asked_at)}</span>
            </p>
            {q.text_en && (
              <p lang="hi" className="text-[14px] text-ink-muted">{q.text_hi}</p>
            )}
            {q.answered_at ? (
              <div className="mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1 rounded-xl bg-canvas px-3.5 py-2.5">
                {q.answer_en && <span className="text-[16px] font-bold text-stamp">{q.answer_en}</span>}
                {q.answer_text && <PatientQuote className="text-[16px]">“{q.answer_text}”</PatientQuote>}
              </div>
            ) : (
              <p className="mt-2 inline-flex items-center gap-2 text-[14px] text-marigold-deep">
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> Waiting for the patient
              </p>
            )}
          </div>
        </li>
      ))}
    </ol>
  );
}

function SentSummary({ rx, sessionId, onNext }: { rx: Prescription; sessionId: number; onNext: () => void }) {
  return (
    <div className="flex flex-col gap-5">
      <div className="rounded-2xl bg-done-soft p-5">
        <p className="flex items-center gap-2 text-[18px] font-bold text-done">
          <CheckCircle2 className="h-5 w-5" aria-hidden="true" /> Prescription sent
        </p>
        <p className="mt-1 text-[15px] text-ink-muted">
          The patient is hearing it in Hindi now and can download the slip.
          {rx.approved_at && ` Sent at ${time(rx.approved_at)}.`}
        </p>
      </div>
      <ul className="flex flex-col gap-2">
        {rx.items.map((i, k) => (
          <li key={k} className="rounded-xl border border-line px-4 py-3">
            <p className="font-semibold text-ink">
              {i.medicine} {i.strength}
            </p>
            <p lang="hi" className="text-[14px] text-ink-muted">{i.explain_hi}</p>
          </li>
        ))}
      </ul>
      {rx.advice.length > 0 && (
        <p className="text-[15px] text-ink-muted">Advice: {rx.advice.map((a) => a.en).join("; ")}</p>
      )}
      <div className="flex flex-wrap gap-2">
        <Button asChild variant="outline">
          <a href={`/api/sessions/${sessionId}/prescription.pdf`} download>
            <Download className="h-4 w-4" aria-hidden="true" /> Download PDF
          </a>
        </Button>
        <Button onClick={onNext}>Next patient</Button>
      </div>
    </div>
  );
}

export default function DoctorConsult() {
  const { sessionId = "" } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<"ask" | "prescribe">("ask");

  const { data: queue = [] } = useQuery<QueueEntry[]>({
    queryKey: ["queue"],
    queryFn: () => api.get<QueueEntry[]>("/doctor/queue"),
    refetchInterval: 2500,
  });
  const { data: history, isError } = useQuery<History>({
    queryKey: ["history", sessionId],
    queryFn: () => api.get<History>(`/doctor/sessions/${sessionId}`),
    refetchInterval: 2000,
  });

  // Opening the visit tells the patient's screen that the doctor is reading.
  useEffect(() => {
    setTab("ask");
    void api.post(`/doctor/sessions/${sessionId}/open`).then(() => {
      void queryClient.invalidateQueries({ queryKey: ["queue"] });
      void queryClient.invalidateQueries({ queryKey: ["history", sessionId] });
    });
  }, [sessionId, queryClient]);

  const patchFinding = useMutation({
    mutationFn: ({ id, patch }: { id: number; patch: { label_en?: string; duration?: string } }) =>
      api.patch<FindingOut>(`/doctor/findings/${id}`, patch),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["history", sessionId] }),
  });

  const close = useMutation({
    mutationFn: () => api.post(`/doctor/sessions/${sessionId}/seen`),
    onSuccess: () => {
      void queryClient.invalidateQueries();
      navigate("/doctor");
    },
  });

  const nextPatient = useCallback(() => {
    const next = queue.find((e) => String(e.id) !== sessionId && e.status !== "intake" && e.status !== "follow_up");
    navigate(next ? `/doctor/${next.id}` : "/doctor");
  }, [navigate, queue, sessionId]);

  // J / K move through the queue.
  const idx = queue.findIndex((e) => String(e.id) === sessionId);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.key === "j" && idx + 1 < queue.length) navigate(`/doctor/${queue[idx + 1].id}`);
      if (e.key === "k" && idx > 0) navigate(`/doctor/${queue[idx - 1].id}`);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [idx, navigate, queue]);

  const openQuestion = history?.questions.find((q) => !q.answered_at) ?? null;
  const askedTexts = useMemo(() => new Set(history?.questions.map((q) => q.text_hi) ?? []), [history?.questions]);
  const s = history?.session;
  const closed = s?.status === "done" || s?.status === "seen";
  const firstName = (s?.name ?? "the patient").split(" ")[0];

  return (
    <DoctorShell wide>
      <div className="grid flex-1 xl:grid-cols-[260px_minmax(0,1fr)_460px] lg:grid-cols-[minmax(0,1fr)_440px]">
        {/* Queue rail */}
        <aside className="hidden border-r border-line bg-paper xl:block">
          <div className="sticky top-16 max-h-[calc(100vh-4rem)] overflow-y-auto p-3">
            <Link to="/doctor" className="mb-2 flex items-center gap-2 rounded-lg px-2 py-1.5 text-[14px] font-semibold text-ink-muted hover:text-ink">
              <ArrowLeft className="h-4 w-4" aria-hidden="true" /> All patients
            </Link>
            <ul className="flex flex-col gap-1">
              {queue.map((e) => (
                <li key={e.id}>
                  <Link
                    to={`/doctor/${e.id}`}
                    className={cn(
                      "flex items-center gap-3 rounded-xl border px-3 py-2.5",
                      String(e.id) === sessionId ? "border-stamp bg-stamp-soft/60" : "border-transparent hover:bg-canvas"
                    )}
                  >
                    <span
                      aria-hidden="true"
                      className={cn("h-8 w-1 rounded-full", e.triage === "red" ? "bg-alert" : e.triage === "amber" ? "bg-marigold" : "bg-line")}
                    />
                    <span className="min-w-0 flex-1">
                      <span className="flex items-center justify-between gap-2">
                        <span lang="hi" className="truncate text-[15px] font-semibold text-ink">{e.name}</span>
                        <span className="tabular text-[13px] text-ink-faint">#{e.token_no}</span>
                      </span>
                      <span className={cn("block truncate text-[13px]", e.triage === "red" ? "text-alert" : "text-ink-muted")}>
                        {e.chief_complaint_en}
                      </span>
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
            <p className="mt-3 px-2 text-[12px] text-ink-faint">J and K move between patients</p>
          </div>
        </aside>

        {/* History */}
        <main className="min-w-0 px-5 py-6 sm:px-8">
          {isError ? (
            <p className="py-16 text-center text-alert">This visit could not be loaded.</p>
          ) : !history || !s ? (
            <p className="flex items-center justify-center gap-2 py-16 text-ink-muted">
              <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" /> Loading the history
            </p>
          ) : (
            <div className="mx-auto flex max-w-[860px] flex-col gap-4">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-3">
                    <h1 lang="hi" className="text-[30px] font-bold leading-tight text-ink">{s.name ?? "Unnamed"}</h1>
                    <span className="text-[18px] text-ink-muted">{demographics(s)}</span>
                    {s.triage === "red" && <UrgentStamp className="text-[13px]" />}
                  </div>
                  <div className="mt-1 flex flex-wrap items-center gap-3 text-[15px] text-ink-muted">
                    <span className="tabular font-semibold">Token #{s.token_no}</span>
                    <StatusPill entry={{ status: s.status, awaiting_answer: !!openQuestion, doctor_name: s.doctor_name }} />
                    {s.submitted_at && (
                      <span className="inline-flex items-center gap-1">
                        <Clock className="h-4 w-4" aria-hidden="true" /> sent at {time(s.submitted_at)}
                      </span>
                    )}
                  </div>
                </div>
                {!closed && (
                  <Button variant="ghost" size="sm" onClick={() => close.mutate()} disabled={close.isPending}>
                    <XCircle className="h-4 w-4" aria-hidden="true" /> Close without prescription
                  </Button>
                )}
              </div>

              {history.alerts.map((a, i) => (
                <div key={i} role="alert" className="rounded-[20px] bg-alert p-5 text-white">
                  <p className="flex items-center gap-3 text-[18px] font-bold">
                    <AlertTriangle className="h-6 w-6 shrink-0" aria-hidden="true" /> {a.alert_en}
                  </p>
                  {a.trigger_words && (
                    <p className="mt-2 pl-9 text-[15px] text-white/85">
                      Patient said: <span lang="hi" className="rounded bg-white/15 px-1.5 py-0.5 text-white">{a.trigger_words}</span>
                    </p>
                  )}
                </div>
              ))}

              <Card title="Chief complaint">
                <p className="text-[24px] font-semibold leading-snug text-ink">{history.chief_complaint_en}</p>
                {history.asked_for_medicine && (
                  <p className="mt-2 inline-flex items-center gap-2 rounded-lg bg-stamp-soft px-3 py-1 text-[14px] font-semibold text-stamp">
                    <Pill className="h-4 w-4" aria-hidden="true" /> Asked for medicine at the kiosk
                  </p>
                )}
              </Card>

              <Card title="Symptoms, with the patient's words">
                <SymptomTable findings={history.findings} onEdit={(id, patch) => patchFinding.mutate({ id, patch })} />
              </Card>

              {history.questions.length > 0 && (
                <Card title="Your questions and the answers">
                  <Conversation questions={history.questions} />
                </Card>
              )}

              <Card>
                <TranscriptPanel transcript={history.transcript} />
              </Card>

              <p className="py-2 text-center text-[13px] text-ink-faint">
                Built from the patient's own speech. No diagnosis has been made.
              </p>
            </div>
          )}
        </main>

        {/* Consult panel */}
        <aside className="border-t border-line bg-paper lg:border-l lg:border-t-0">
          <div className="lg:sticky lg:top-16 lg:max-h-[calc(100vh-4rem)] lg:overflow-y-auto">
            {history?.prescription && closed ? (
              <div className="p-5">
                <SentSummary rx={history.prescription} sessionId={Number(sessionId)} onNext={nextPatient} />
              </div>
            ) : closed ? (
              <div className="p-6 text-[15px] text-ink-muted">This visit was closed without a prescription.</div>
            ) : (
              <>
                <div role="tablist" aria-label="Consult" className="sticky top-0 z-10 grid grid-cols-2 border-b border-line bg-paper">
                  {(
                    [
                      ["ask", "Ask the patient", MessageCircleQuestion],
                      ["prescribe", "Prescribe", Pill],
                    ] as const
                  ).map(([k, label, Icon]) => (
                    <button
                      key={k}
                      role="tab"
                      type="button"
                      aria-selected={tab === k}
                      onClick={() => setTab(k)}
                      className={cn(
                        "flex items-center justify-center gap-2 border-b-2 py-3.5 text-[15px] font-bold",
                        tab === k ? "border-stamp text-stamp" : "border-transparent text-ink-muted hover:text-ink"
                      )}
                    >
                      <Icon className="h-4 w-4" aria-hidden="true" /> {label}
                      {k === "ask" && openQuestion && <span className="h-2 w-2 rounded-full bg-marigold" aria-label="waiting for answer" />}
                    </button>
                  ))}
                </div>
                <div className="p-5">
                  {/* Both stay mounted so a half-written prescription survives switching tabs. */}
                  <div className={tab === "ask" ? "" : "hidden"}>
                    <AskPanel
                      key={sessionId}
                      sessionId={Number(sessionId)}
                      patientName={firstName}
                      openQuestion={openQuestion}
                      askedTemplateTexts={askedTexts}
                    />
                  </div>
                  <div className={tab === "prescribe" ? "" : "hidden"}>
                    <PrescribePanel
                      key={sessionId}
                      sessionId={Number(sessionId)}
                      patientName={firstName}
                      onSent={() => undefined}
                    />
                  </div>
                </div>
              </>
            )}
          </div>
        </aside>
      </div>
    </DoctorShell>
  );
}
