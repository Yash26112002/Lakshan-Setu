import { useConfig } from "@/lib/useConfig";
import { useT } from "@/i18n";
import { cn } from "@/lib/utils";

/** Shown next to a disabled microphone when the server has no Sarvam key. */
export function VoiceOffNote({ className }: { className?: string }) {
  const { data: config } = useConfig();
  const t = useT();
  if (!config || config.voice) return null;
  return (
    <p role="status" lang="en" className={cn("text-[15px] text-ink-muted", className)}>
      {t.app.voiceOff}
    </p>
  );
}
