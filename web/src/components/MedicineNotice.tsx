import { Stethoscope } from "lucide-react";

export function MedicineNotice() {
  return (
    <div role="status" className="flex w-full items-center gap-4 rounded-[22px] border border-stamp/20 bg-stamp-soft p-5 text-ink">
      <Stethoscope className="h-8 w-8 shrink-0 text-stamp" aria-hidden="true" />
      <p lang="hi" className="text-[21px] leading-relaxed">दवाई डॉक्टर साहब ही बताएंगे। आप अपनी तकलीफ़ बताते रहिए।</p>
    </div>
  );
}
