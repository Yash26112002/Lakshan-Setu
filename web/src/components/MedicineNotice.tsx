import { Stethoscope } from "lucide-react";
import { En, useEn, useLanguage, useT } from "@/i18n";

export function MedicineNotice() {
  const t = useT();
  const en = useEn();
  const { htmlLang } = useLanguage();
  return (
    <div role="status" className="flex w-full items-center gap-4 rounded-[22px] border border-stamp/20 bg-stamp-soft p-5 text-ink">
      <Stethoscope className="h-8 w-8 shrink-0 text-stamp" aria-hidden="true" />
      <p lang={htmlLang} className="text-[21px] leading-relaxed">
        {t.medicineNotice}
        <En className="text-ink-muted">{en.medicineNotice}</En>
      </p>
    </div>
  );
}
