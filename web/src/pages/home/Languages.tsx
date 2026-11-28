import { htmlLangOf, languageCompare, liveLanguages } from "@/content/site";
import { Container, Section, SectionHead } from "./Section";

/** Same complaint said in each live language, and the one English line the doctor reads. */
export function Languages() {
    return (
        <Section id="languages" tone="canvas">
            <Container>
                <SectionHead title="One problem, many languages, one clear page" sub="Patients speak the way they speak at home. The doctor reads the same short English line every time." />
                <div className="max-w-[40rem]">
                    <ul className="flex flex-wrap gap-2 pt-5" aria-label="Supported languages">
                        {liveLanguages.map((l) => (
                            <li key={l.code} className="rounded-full border border-line bg-paper px-3.5 py-1.5 text-[14px]">
                                <span lang={l.htmlLang} className="font-semibold text-ink">{l.native}</span>
                                <span className="ml-2 text-ink-muted">{l.name}</span>
                            </li>
                        ))}
                    </ul>
                </div>

                <ul className="mt-10 flex flex-col gap-5">
                    {languageCompare.map((row) => {
                        const cells = liveLanguages.filter((l) => row.phrases[l.code as keyof typeof row.phrases]);
                        return (
                            <li key={row.meaning} className="overflow-hidden rounded-[22px] border border-line bg-paper shadow-slip">
                                <p className="border-b border-line px-6 py-3 text-[15px] text-ink-muted">Patient means: {row.meaning}</p>
                                <div className="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
                                    {cells.map((l) => (
                                        <div key={l.code} className="rounded-xl border border-line bg-canvas px-5 py-4">
                                            <p className="text-[13px] font-semibold text-ink-faint">{l.name}</p>
                                            <p lang={htmlLangOf(l.code)} className="mt-1 font-display text-[26px] leading-snug text-ink">
                                                <span className="hl">{row.phrases[l.code as keyof typeof row.phrases]}</span>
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
                        );
                    })}
                </ul>
                <p className="mt-8 text-center text-[15px] text-ink-muted">More regional languages are being added.</p>
            </Container>
        </Section>
    );
}
