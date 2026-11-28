import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { ConfigResponse } from "@/lib/types";

/** Small status pill: which speech engine is active. */
export function ModeBadge({ className = "" }: { className?: string }) {
  const { data: config } = useQuery<ConfigResponse>({
    queryKey: ["config"],
    queryFn: () => api.get<ConfigResponse>("/config"),
    staleTime: 60_000,
  });
  if (!config) return null;
  const sarvam = config.mode === "sarvam";
  return (
    <span
      title={`${config.lexicon_size} phrases in the lexicon`}
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[13px] font-semibold ${
        sarvam ? "border-done/30 bg-done-soft text-done" : "border-stamp/20 bg-stamp-soft text-stamp"
      } ${className}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${sarvam ? "bg-done" : "bg-stamp"}`} />
      {sarvam ? "Sarvam voice" : "Browser voice"}
    </span>
  );
}
