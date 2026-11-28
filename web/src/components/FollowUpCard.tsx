import { useEffect } from "react";
import {
  Activity,
  AlertCircle,
  Check,
  CloudRain,
  Droplets,
  EyeOff,
  Frown,
  HeartPulse,
  HelpCircle,
  X,
  Calendar,
  Sun,
  RotateCw,
  Utensils,
  Wind,
  Zap,
} from "lucide-react";
import type { FollowUpQuestion } from "@/lib/types";

interface FollowUpCardProps {
  followUp: FollowUpQuestion;
  disabled?: boolean;
  onSelect: (code: string) => void;
}

function OptionIcon({ name }: { name: string }) {
  const cls = "w-6 h-6 shrink-0";
  switch (name) {
    case "utensils":
      return <Utensils className={cls} />;
    case "frown":
      return <Frown className={cls} />;
    case "cloud-rain":
      return <CloudRain className={cls} />;
    case "zap":
      return <Zap className={cls} />;
    case "rotate-cw":
      return <RotateCw className={cls} />;
    case "eye-off":
      return <EyeOff className={cls} />;
    case "heart-pulse":
      return <HeartPulse className={cls} />;
    case "alert-circle":
      return <AlertCircle className={cls} />;
    case "droplets":
      return <Droplets className={cls} />;
    case "wind":
      return <Wind className={cls} />;
    case "activity":
      return <Activity className={cls} />;
    case "check":
      return <Check className={cls} />;
    case "x":
      return <X className={cls} />;
    case "calendar":
      return <Calendar className={cls} />;
    case "sun":
      return <Sun className={cls} />;
    default:
      return <HelpCircle className={cls} />;
  }
}

export { OptionIcon };

export function FollowUpCard({ followUp, disabled, onSelect }: FollowUpCardProps) {
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA") return;
      const num = Number(e.key);
      if (num >= 1 && num <= followUp.options.length) {
        e.preventDefault();
        if (!disabled) onSelect(followUp.options[num - 1].code);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [followUp, disabled, onSelect]);

  return (
    <section
      aria-label="Follow-up question"
      className="w-full rounded-[24px] border-2 border-marigold bg-marigold-soft p-6 flex flex-col gap-4"
    >
      <p className="text-[15px] font-semibold text-marigold-deep">एक सवाल, ताकि डॉक्टर सही समझें</p>
      <p lang="hi" className="font-display text-[28px] text-ink leading-snug">
        {followUp.question_hi}
      </p>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {followUp.options.map((opt, idx) => (
          <button
            key={opt.code}
            type="button"
            disabled={disabled}
            onClick={() => onSelect(opt.code)}
            className="min-h-[72px] px-5 py-3 rounded-2xl bg-paper border-2 border-marigold/50 hover:border-marigold flex items-center gap-3 text-left text-[22px] font-semibold text-ink transition-colors disabled:opacity-50"
          >
            <OptionIcon name={opt.icon} />
            <span className="flex-1">{opt.label_hi}</span>
            <span className="text-[13px] text-ink-muted px-2 py-0.5 rounded-md bg-canvas tabular">
              {idx + 1}
            </span>
          </button>
        ))}
      </div>
    </section>
  );
}
