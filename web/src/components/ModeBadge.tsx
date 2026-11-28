import { useConfig } from "@/lib/useConfig";

/** Small status pill: is voice on, or is the app typing-only. */
export function ModeBadge({ className = "" }: { className?: string }) {
  const { data: config } = useConfig();
  if (!config) return null;
  const on = config.voice;
  return (
    <span
      title={`${config.lexicon_size} phrases in the lexicon`}
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[13px] font-semibold ${
        on ? "border-done/30 bg-done-soft text-done" : "border-stamp/20 bg-stamp-soft text-stamp"
      } ${className}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${on ? "bg-done" : "bg-stamp"}`} />
      {on ? "Voice on" : "Typing only"}
    </span>
  );
}
