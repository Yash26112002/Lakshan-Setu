import { languageCompare } from "@/content/site";

const COLUMNS = [
    { key: "hi", label: "Hindi", lang: "hi" },
    { key: "hr", label: "Haryanvi", lang: "hi" },
    { key: "pa", label: "Punjabi", lang: "pa" },
] as const;

/** Same complaint said in three languages, and the one English line the doctor reads. */
export function Languages() {
    return (
        <section id="languages" className="scroll-mt-20 bg-canvas py-20 lg:py-24">
            <div className="mx-auto w-full max-w-[1200px] px-5 sm:px-8">
                <div className="max-w-[40rem]">
                    <h2 className="font-display text-[34px] leading-[1.15] text-ink sm:text-[44px]">
                        One problem, three languages, one clear page
                    </h2>
                    <p className="mt-3 text-[18px] text-ink-muted">
                        Patients speak the way they speak at home. The doctor reads the same short English line every time.
                    </p>
                </div>

                <ul className="mt-12 flex flex-col gap-5">
                    {languageCompare.map((row) => (
                        <li key={row.meaning} className="overflow-hidden rounded-[22px] border border-line bg-paper">
                            <p className="border-b border-line px-6 py-3 text-[15px] text-ink-muted">Patient means: {row.meaning}</p>
                            <div className="grid divide-y divide-line md:grid-cols-3 md:divide-x md:divide-y-0">
                                {COLUMNS.map((c) => (
                                    <div key={c.key} className="px-6 py-4">
                                        <p className="text-[13px] font-semibold text-ink-faint">{c.label}</p>
                                        <p lang={c.lang} className="mt-1 font-display text-[26px] leading-snug text-ink">
                                            <span className="hl">{row[c.key]}</span>
                                        </p>
                                    </div>
                                ))}
                            </div>
                            <div className="border-t border-line bg-paper px-6 py-4">
                                <p className="text-[16px]">
                                    <span className="text-ink-muted">Doctor sees </span>
                                    <span className="font-semibold text-ink">{row.doctor}</span>
                                </p>
                            </div>
                        </li>
                    ))}
                </ul>
            </div>
        </section>
    );
}