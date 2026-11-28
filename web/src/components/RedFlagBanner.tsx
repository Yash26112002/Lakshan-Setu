import { AlertTriangle } from "lucide-react";

export function RedFlagBanner({ alertHi = "तुरंत डॉक्टर को दिखाइए, यह ज़रूरी है।" }: { alertHi?: string }) {
  return (
    <div role="alert" className="flex w-full items-start gap-4 rounded-[22px] bg-alert p-6 text-white shadow-lift">
      <AlertTriangle className="mt-1 h-9 w-9 shrink-0" aria-hidden="true" />
      <div>
        <p lang="hi" className="text-[26px] font-bold leading-snug">{alertHi}</p>
        <p lang="hi" className="mt-1 text-[18px] text-white/85">डॉक्टर को सबसे पहले बता दिया गया है।</p>
      </div>
    </div>
  );
}
