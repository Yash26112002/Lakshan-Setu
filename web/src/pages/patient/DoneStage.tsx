import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { CalendarClock, CheckCircle2, Download, Home, Moon, RotateCcw, Sun, Sunrise, Volume2 } from "lucide-react";
import { VoiceAnswer } from "@/components/patient/VoiceAnswer";
import { Button } from "@/components/ui/button";
import { En, useEn, useLanguage, useT } from "@/i18n";
import type { PatientState, Prescription, RxLine } from "@/lib/types";
import { downloadPrescription } from "@/lib/prescription";
import { useConfig } from "@/lib/useConfig";
import { answerKind } from "@/lib/yesNo";
import { cn } from "@/lib/utils";
import { adviceText, durationText, englishLine, explainText, followUpEnglish, followUpText, rxLang, timingText } from "@/lib/rxText";
import type { Speaker } from "./PatientApp";

const SLOTS: Array<{ key: keyof RxLine["slots"]; Icon: typeof Sun }> = [
  { key: "morning", Icon: Sunrise },
  { key: "afternoon", Icon: Sun },
  { key: "night", Icon: Moon },
];

// Medicine and advice text is shown, and read aloud, in the patient's own language (Hindi or Punjabi).
function MedicineCard({ item, index, onListen }: { item: RxLine; index: number; onListen: () => void }) {
  const t = useT();
  const en = useEn();
  const { htmlLang, lang } = useLanguage();
  const rl = rxLang(lang);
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
            <p lang={rl} className="mt-2 text-[19px] leading-relaxed text-ink">{explainText(item, rl)}</p>
            <En>{englishLine(item)}</En>
          </div>
        </div>
        <Button variant="outline" size="icon" onClick={onListen} aria-label={t.done.listenTo(item.medicine)} className="shrink-0">
          <Volume2 className="h-5 w-5" />
        </Button>
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-2 pl-11">
        {SLOTS.map(({ key, Icon }) => {
          const on = item.slots[key];
          const label = t.done.slots[key];
          return (
            <span
              key={key}
              lang={htmlLang}
              aria-label={`${label}: ${on ? t.done.yes : t.done.no}`}
              className={cn(
                "inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-[18px] font-semibold",
                on ? "bg-stamp text-white" : "bg-canvas text-ink-faint/70"
              )}
            >
              <Icon className="h-5 w-5 shrink-0" aria-hidden="true" />
              <span className="flex flex-col leading-tight">
                {label}
                <En size="sm" onDark={on} className={cn("mt-0", !on && "text-ink-faint")}>{en.done.slots[key]}</En>
              </span>
            </span>
          );
        })}
        {timingText(item, rl) && (
          <span lang={rl} className="rounded-xl bg-marigold-soft px-3.5 py-2 text-[18px] font-semibold text-marigold-deep">
            {timingText(item, rl)}
          </span>
        )}
        {durationText(item, rl) && (
          <span lang={rl} className="rounded-xl border border-line px-3.5 py-2 text-[18px] font-semibold text-ink">
            {durationText(item, rl)}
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
  const t = useT();
  const en = useEn();
  const { htmlLang, lang } = useLanguage();
  const rl = rxLang(lang);
  const [highlightDownload, setHighlightDownload] = useState(false);
  const downloadRef = useRef<HTMLButtonElement>(null);
  const [downloadFailed, setDownloadFailed] = useState(false);
  const askRef = useRef<HTMLElement>(null);
  const name = state.name ?? "";

  // "Do you want to download the slip?" is asked out loud, so it needs working voice.
  const { data: config } = useConfig();
  const voiceOn = useRef(false);
  voiceOn.current = !!config?.voice;
  // idle: not asked (yet). asking: listening for the answer. yes / no: answered.
  const [ask, setAsk] = useState<"idle" | "asking" | "yes" | "no">("idle");
  const [attempt, setAttempt] = useState(0);

  // Thank the patient, point at the download button, then ask whether they want it (once per visit).
  const spoken = useRef(false);
  useEffect(() => {
    if (spoken.current) return;
    spoken.current = true;
    void (async () => {
      await speaker.say(t.done.thanks(name));
      setHighlightDownload(true);
      downloadRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
      await speaker.say(t.done.pointDownload);
      if (voiceOn.current) {
        await speaker.say(t.done.askDownload);
        setAsk("asking");
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (ask === "asking") askRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [ask]);

  /** The patient answered the download question, by voice or by typing. A yes presses the download button. */
  const onDownloadAnswer = (text: string) => {
    const kind = answerKind(text, lang);
    if (kind === "yes") {
      setAsk("yes");
      downloadRef.current?.click(); // the same button the patient could tap
      void speaker.say(t.done.downloadStarted);
    } else if (kind === "no") {
      setAsk("no");
      void speaker.say(t.done.downloadSkipped);
    } else if (attempt === 0) {
      // Not a yes or a no: ask once more, then leave the button for them.
      setAttempt(1);
      setAsk("idle");
      void (async () => {
        await speaker.say(t.done.askAgain);
        setAsk("asking");
      })();
    } else {
      setAsk("no");
    }
  };

  const readAll = () => {
    const parts = [
      ...prescription.items.map((i) => explainText(i, rl)),
      ...prescription.advice.map((a) => adviceText(a, rl)),
      followUpText(prescription, rl),
    ].filter(Boolean);
    void speaker.say(parts.join(" "), rl);
  };

  return (
    <div className="flex flex-col gap-6">
      <section className="rounded-[28px] border border-line bg-paper px-7 py-8 shadow-slip">
        <CheckCircle2 className="h-12 w-12 text-done" aria-hidden="true" />
        <h1 lang={htmlLang} className="mt-3 font-display text-[44px] leading-tight text-ink sm:text-[52px]">
          {t.done.heading(name)}
        </h1>
        <En className="font-sans">{en.done.heading(name)}</En>
        <p lang={htmlLang} className="mt-2 text-[22px] text-ink-muted">
          {t.done.wrote}
          {prescription.doctor && <span className="text-ink"> {prescription.doctor.name}</span>}
        </p>
        <En>{en.done.wrote}</En>
      </section>

      {prescription.items.length > 0 && (
        <section>
          <div className="mb-3 flex items-end justify-between gap-4">
            <h2 lang={htmlLang} className="font-display text-[28px] leading-tight text-ink">
              {t.done.yourMedicines}
              <En className="font-sans">{en.done.yourMedicines}</En>
            </h2>
            <Button variant="outline" onClick={readAll} className="h-auto min-h-11 py-1.5">
              <Volume2 className="h-5 w-5 shrink-0" aria-hidden="true" />
              <span className="flex flex-col items-start leading-tight">
                <span lang={htmlLang}>{t.done.hearAll}</span>
                <En size="sm" className="mt-0">{en.done.hearAll}</En>
              </span>
            </Button>
          </div>
          <ul className="flex flex-col gap-3">
            {prescription.items.map((item, i) => (
              <MedicineCard key={i} item={item} index={i} onListen={() => void speaker.say(explainText(item, rl), rl)} />
            ))}
          </ul>
        </section>
      )}

      {(prescription.advice.length > 0 || followUpText(prescription, rl)) && (
        <section className="rounded-[22px] border border-line bg-paper px-6 py-5">
          <h2 lang={htmlLang} className="text-[18px] font-semibold text-ink-muted">
            {t.done.adviceTitle}
            <En className="font-normal">{en.done.adviceTitle}</En>
          </h2>
          <ul className="mt-3 flex flex-col gap-2">
            {prescription.advice.map((a) => (
              <li key={a.code} className="flex items-start gap-3 text-[20px] text-ink">
                <CheckCircle2 className="mt-1 h-5 w-5 shrink-0 text-done" aria-hidden="true" />
                <span>
                  <span lang={rl}>{adviceText(a, rl)}</span>
                  {/* Custom advice with no translation is already shown in English: do not repeat it. */}
                  {adviceText(a, rl) !== a.en && <En>{a.en}</En>}
                </span>
              </li>
            ))}
          </ul>
          {followUpText(prescription, rl) && (
            <p className="mt-4 flex items-center gap-3 rounded-xl border-l-4 border-marigold bg-marigold-soft px-4 py-3 text-[20px] font-semibold text-ink">
              <CalendarClock className="h-6 w-6 shrink-0 text-marigold-deep" aria-hidden="true" />
              <span>
                <span lang={rl}>{followUpText(prescription, rl)}</span>
                <En className="font-medium text-ink-muted">{followUpEnglish(prescription)}</En>
              </span>
            </p>
          )}
        </section>
      )}

      {ask !== "idle" && (
        <section
          ref={askRef}
          aria-label={t.done.askDownload}
          className="rounded-[22px] border-2 border-marigold bg-marigold-soft px-6 py-5"
        >
          <p lang={htmlLang} className="text-[22px] font-semibold leading-snug text-ink" aria-live="polite">
            {ask === "yes" ? t.done.downloadStarted : ask === "no" ? t.done.downloadSkipped : t.done.askDownload}
            <En className="font-medium text-ink-muted">
              {ask === "yes" ? en.done.downloadStarted : ask === "no" ? en.done.downloadSkipped : en.done.askDownload}
            </En>
          </p>
          {ask === "asking" && (
            <div className="mt-4">
              <VoiceAnswer
                key={attempt}
                autoStart
                label={t.done.yesNoLabel}
                labelEn={en.done.yesNoLabel}
                onSubmit={(text) => onDownloadAnswer(text)}
              />
            </div>
          )}
        </section>
      )}

      <button
        ref={downloadRef}
        type="button"
        onClick={() => {
          setAsk((a) => (a === "asking" ? "yes" : a)); // tapping it yourself ends the question
          setDownloadFailed(false);
          // The PDF address is signed for 5 minutes, so a fresh one is asked for at every tap.
          downloadPrescription(state.id).catch(() => setDownloadFailed(true));
        }}
        className={cn(
          "flex h-[84px] w-full items-center justify-center gap-3 rounded-[22px] bg-done px-6 text-[24px] font-bold text-white transition-colors hover:bg-done/90",
          highlightDownload && "animate-soft-pulse"
        )}
      >
        <Download className="h-8 w-8 shrink-0" aria-hidden="true" />
        <span className="flex flex-col leading-tight">
          <span lang={htmlLang}>{t.done.download}</span>
          <En size="sm" onDark className="mt-0.5 font-medium">{en.done.download}</En>
        </span>
      </button>
      {downloadFailed && (
        <p role="alert" lang={htmlLang} className="-mt-3 text-center text-[18px] font-semibold text-alert">
          {t.done.downloadError}
          <En className="font-normal text-alert">{en.done.downloadError}</En>
        </p>
      )}
      <p lang={htmlLang} className="-mt-3 text-center text-[17px] text-ink-muted">
        {t.done.showChemist}
        <En>{en.done.showChemist}</En>
      </p>

      <div className="flex flex-col items-center gap-3 pt-2 sm:flex-row sm:justify-center">
        <Button asChild size="lg" onClick={onNewPatient} className="w-full sm:w-auto">
          <Link to="/">
            <Home className="h-5 w-5 shrink-0" aria-hidden="true" />
            <span className="flex flex-col items-start leading-tight">
              <span lang={htmlLang}>{t.done.goHome}</span>
              <En size="sm" onDark className="mt-0">{en.done.goHome}</En>
            </span>
          </Link>
        </Button>
        <Button variant="ghost" size="lg" onClick={onNewPatient} className="w-full sm:w-auto">
          <RotateCcw className="h-5 w-5 shrink-0" aria-hidden="true" />
          <span className="flex flex-col items-start leading-tight">
            <span lang={htmlLang}>{t.done.newPatient}</span>
            <En size="sm" className="mt-0">{en.done.newPatient}</En>
          </span>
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
  const t = useT();
  const en = useEn();
  const { htmlLang } = useLanguage();
  const spoken = useRef(false);
  useEffect(() => {
    if (spoken.current) return;
    spoken.current = true;
    void speaker.say(t.done.closedThanks(state.name ?? ""));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <section className="rounded-[28px] border border-line bg-paper px-7 py-10 text-center shadow-slip">
      <CheckCircle2 className="mx-auto h-12 w-12 text-done" aria-hidden="true" />
      <h1 lang={htmlLang} className="mt-3 font-display text-[44px] text-ink">{t.done.heading(state.name ?? "")}</h1>
      <En className="font-sans">{en.done.heading(state.name ?? "")}</En>
      <p lang={htmlLang} className="mt-2 text-[22px] text-ink-muted">{t.done.closedBody}</p>
      <En>{en.done.closedBody}</En>
      <Button size="lg" className="mt-8" onClick={onNewPatient}>
        <RotateCcw className="h-5 w-5 shrink-0" aria-hidden="true" />
        <span className="flex flex-col items-start leading-tight">
          <span lang={htmlLang}>{t.done.newPatient}</span>
          <En size="sm" onDark className="mt-0">{en.done.newPatient}</En>
        </span>
      </Button>
    </section>
  );
}
