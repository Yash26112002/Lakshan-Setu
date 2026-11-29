import { Link } from "react-router-dom";
import { ArrowLeft, RotateCcw } from "lucide-react";
import { LogoMark } from "@/components/brand/Logo";
import { setStoredVisit } from "@/lib/auth";
import { useDemoEnabled } from "@/lib/useDoctor";

/** Both screens side by side in one window, for the demo video. */
export default function Demo() {
  const demoOn = useDemoEnabled();
  const resetPatient = () => {
    setStoredVisit(null);
    const frame = document.getElementById("patient-frame") as HTMLIFrameElement | null;
    frame?.contentWindow?.location.reload();
  };

  if (demoOn === false) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-ink p-6 text-center text-white">
        <p className="font-display text-[28px]">The live demo is switched off on this site.</p>
        <p className="max-w-md text-[17px] text-white/70">It signs in as a shared demo doctor, so it only runs on test copies. You can still try the patient kiosk.</p>
        <div className="flex gap-3">
          <Link to="/patient" className="rounded-xl bg-marigold px-5 py-3 text-[16px] font-semibold text-ink">Try the kiosk</Link>
          <Link to="/" className="rounded-xl px-5 py-3 text-[16px] text-white/80 hover:bg-white/10">Home</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-screen flex-col bg-ink">
      <header className="flex h-12 shrink-0 items-center justify-between gap-4 px-4 text-white">
        <div className="flex items-center gap-3">
          <Link to="/" className="inline-flex items-center gap-2 rounded-lg px-2 py-1 text-[14px] text-white/70 hover:text-white">
            <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Home
          </Link>
          <LogoMark className="h-6 w-6" inverted />
          <span className="text-[15px] font-semibold">Live demo: patient kiosk and doctor desk</span>
        </div>
        <button
          type="button"
          onClick={resetPatient}
          className="inline-flex items-center gap-2 rounded-lg px-3 py-1 text-[14px] text-white/80 hover:bg-white/10 hover:text-white"
        >
          <RotateCcw className="h-4 w-4" aria-hidden="true" /> New patient
        </button>
      </header>
      <div className="grid flex-1 grid-cols-1 gap-1 px-1 pb-1 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        <section className="flex min-h-0 flex-col overflow-hidden rounded-xl bg-paper">
          <p className="border-b border-line bg-marigold-soft px-4 py-1.5 text-[13px] font-semibold text-marigold-deep">
            Patient at the kiosk
          </p>
          <iframe
            id="patient-frame"
            title="Patient kiosk"
            src="/patient"
            allow="microphone; autoplay"
            className="min-h-0 w-full flex-1"
          />
        </section>
        <section className="flex min-h-0 flex-col overflow-hidden rounded-xl bg-paper">
          <p className="border-b border-line bg-stamp-soft px-4 py-1.5 text-[13px] font-semibold text-stamp">
            Doctor at the desk
          </p>
          <iframe
            title="Doctor dashboard"
            src="/doctor?demo=1"
            allow="microphone; autoplay"
            className="min-h-0 w-full flex-1"
          />
        </section>
      </div>
    </div>
  );
}
