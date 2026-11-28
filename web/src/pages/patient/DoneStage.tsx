import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { CalendarClock, CheckCircle2, Download, Home, Moon, RotateCcw, Sun, Sunrise, Volume2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { PatientState, Prescription, RxLine } from "@/lib/types";
import { cn } from "@/lib/utils";
import type { Speaker } from "./PatientApp";

const SLOTS: Array<{ key: keyof RxLine["slots"]; label: string; Icon: typeof Sun }> = [
  { key: "morning", label: "सुबह", Icon: Sunrise },
  { key: "afternoon", label: "दोपहर", Icon: Sun },
  { key: "night", label: "रात", Icon: Moon },
];

function MedicineCard({ item, index, onListen }: { item: RxLine; index: number; onListen: () => void }) {
  return (
    <li className="rounded-[22px] border border-line bg-paper p-6">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <span className="tabular mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-stamp-soft text-[15px] font-bold text-stamp">
            {index + 1}
          </span>
          <div>
            <p className="text-[24px] font-bold leading-tight text-ink">
              {item.medicine}
              {item.strength && <span className="ml-2 font-semibold text-ink-muted">{item.strength}</span>}
            </p>
            <p lang="hi" className="mt-2 text-[19px] leading-relaxed text-ink">{item.explain_hi}</p>
          </div>
        </div>
        <Button variant="outline" size="icon" onClick={onListen} aria-label={`${item.medicine} सुनें`} className="shrink-0">
          <Volume2 className="h-5 w-5" />
        </Button>
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-2 pl-11">
        {SLOTS.map(({ key, label, Icon }) => {
          const on = item.slots[key];
          return (
            <span
              key={key}
              lang="hi"
              aria-label={`${label}: ${on ? "हाँ" : "नहीं"}`}
              className={cn(
                "inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-[18px] font-semibold",
                on ? "bg-stamp text-white" : "bg-canvas text-ink-faint/70"
              )}
            >
              <Icon className="h-5 w-5" aria-hidden="true" />
              {label}
            </span>
          );
        })}
        {item.timing_hi && (
          <span lang="hi" className="rounded-xl bg-marigold-soft px-3.5 py-2 text-[18px] font-semibold text-marigold-deep">
            {item.timing_hi}
          </span>
        )}
        {item.duration_hi && (
          <span lang="hi" className="rounded-xl border border-line px-3.5 py-2 text-[18px] font-semibold text-ink">
            {item.duration_hi}
          </span>
        )}
      </div>
    </li>
  );
}

export function DoneStage({
  state,
  prescription,
  speaker,
  onNewPatient,
}: {
  state: PatientState;
  prescription: Prescription;
  speaker: Speaker;
  onNewPatient: () => void;
}) {
  const [highlightDownload, setHighlightDownload] = useState(false);
  const downloadRef = useRef<HTMLAnchorElement>(null);
  const name = state.name ?? "";

  // Thank the patient, then point at the download button (once per visit).
  const spoken = useRef(false);
  useEffect(() => {
    if (spoken.current) return;
    spoken.current = true;
    void (async () => {
      await speaker.say(`धन्यवाद ${name} जी! डॉक्टर साहब ने आपकी दवाई लिख दी है। दवाइयाँ स्क्रीन पर लिखी हैं।`);
      setHighlightDownload(true);
      downloadRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
      await speaker.say("दवाई की पर्ची डाउनलोड करने के लिए यह हरा बटन दबाइए।");
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const readAll = () => {
    const parts = [
      ...prescription.items.map((i) => i.explain_hi),
      ...prescription.advice.map((a) => a.hi),
      prescription.follow_up_hi,
    ].filter(Boolean);
    void speaker.say(parts.join(" "));
  };

  return (
    <div className="flex flex-col gap-6">
      <section className="rounded-[28px] border border-line bg-paper px-7 py-8 shadow-slip">
        <CheckCircle2 className="h-12 w-12 text-done" aria-hidden="true" />
        <h1 lang="hi" className="mt-3 font-display text-[44px] leading-tight text-ink sm:text-[52px]">
          धन्यवाद, {name} जी
        </h1>
        <p lang="hi" className="mt-2 text-[22px] text-ink-muted">
          डॉक्टर साहब ने आपकी दवाई लिख दी है।
          {prescription.doctor && <span className="text-ink"> {prescription.doctor.name}</span>}
        </p>
      </section>

      {prescription.items.length > 0 && (
        <section>
          <div className="mb-3 flex items-end justify-between gap-4">
            <h2 lang="hi" className="font-display text-[28px] text-ink">आपकी दवाइयाँ</h2>
            <Button variant="outline" onClick={readAll}>
              <Volume2 className="h-5 w-5" aria-hidden="true" />
              <span lang="hi">सारी दवाई सुनें</span>
            </Button>
          </div>
          <ul className="flex flex-col gap-3">
            {prescription.items.map((item, i) => (
              <MedicineCard key={i} item={item} index={i} onListen={() => void speaker.say(item.explain_hi)} />
            ))}
          </ul>
        </section>
      )}

      {(prescription.advice.length > 0 || prescription.follow_up_hi) && (
        <section className="rounded-[22px] border border-line bg-paper px-6 py-5">
          <h2 lang="hi" className="text-[18px] font-semibold text-ink-muted">डॉक्टर साहब की सलाह</h2>
          <ul className="mt-3 flex flex-col gap-2">
            {prescription.advice.map((a) => (
              <li key={a.code} lang="hi" className="flex items-start gap-3 text-[20px] text-ink">
                <CheckCircle2 className="mt-1 h-5 w-5 shrink-0 text-done" aria-hidden="true" />
                {a.hi}
              </li>
            ))}
          </ul>
          {prescription.follow_up_hi && (
            <p lang="hi" className="mt-4 flex items-center gap-3 rounded-xl border-l-4 border-marigold bg-marigold-soft px-4 py-3 text-[20px] font-semibold text-ink">
              <CalendarClock className="h-6 w-6 shrink-0 text-marigold-deep" aria-hidden="true" />
              {prescription.follow_up_hi}
            </p>
          )}
        </section>
      )}

      <a
        ref={downloadRef}
        href={`/api/sessions/${state.id}/prescription.pdf`}
        download={`lakshan-setu-prescription-${state.token_no}.pdf`}
        className={cn(
          "flex h-[84px] items-center justify-center gap-3 rounded-[22px] bg-done px-6 text-[24px] font-bold text-white transition-colors hover:bg-done/90",
          highlightDownload && "animate-soft-pulse"
        )}
      >
        <Download className="h-8 w-8" aria-hidden="true" />
        <span lang="hi">दवाई की पर्ची डाउनलोड करें (PDF)</span>
      </a>
      <p lang="hi" className="-mt-3 text-center text-[17px] text-ink-muted">
        यह पर्ची केमिस्ट और घरवालों को दिखा सकते हैं।
      </p>

      <div className="flex flex-col items-center gap-3 pt-2 sm:flex-row sm:justify-center">
        <Button asChild size="lg" onClick={onNewPatient} className="w-full sm:w-auto">
          <Link to="/">
            <Home className="h-5 w-5" aria-hidden="true" />
            <span lang="hi">होम पेज पर जाएँ</span>
          </Link>
        </Button>
        <Button variant="ghost" size="lg" onClick={onNewPatient} className="w-full sm:w-auto">
          <RotateCcw className="h-5 w-5" aria-hidden="true" />
          <span lang="hi">नया मरीज़ शुरू करें</span>
        </Button>
      </div>
    </div>
  );
}

export function ClosedStage({
  state,
  speaker,
  onNewPatient,
}: {
  state: PatientState;
  speaker: Speaker;
  onNewPatient: () => void;
}) {
  const spoken = useRef(false);
  useEffect(() => {
    if (spoken.current) return;
    spoken.current = true;
    void speaker.say(`धन्यवाद ${state.name ?? ""} जी। डॉक्टर साहब ने आपकी बात देख ली है।`);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <section className="rounded-[28px] border border-line bg-paper px-7 py-10 text-center shadow-slip">
      <CheckCircle2 className="mx-auto h-12 w-12 text-done" aria-hidden="true" />
      <h1 lang="hi" className="mt-3 font-display text-[44px] text-ink">धन्यवाद, {state.name} जी</h1>
      <p lang="hi" className="mt-2 text-[22px] text-ink-muted">डॉक्टर साहब ने आपकी बात देख ली है।</p>
      <Button size="lg" className="mt-8" onClick={onNewPatient}>
        <RotateCcw className="h-5 w-5" aria-hidden="true" />
        <span lang="hi">नया मरीज़ शुरू करें</span>
      </Button>
    </section>
  );
}
