import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ChevronRight, Clock, ExternalLink } from "lucide-react";
import { DoctorShell } from "@/components/doctor/DoctorShell";
import { StatusPill, UrgentStamp, demographics } from "@/components/doctor/StatusPill";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type { DoctorStats, QueueEntry } from "@/lib/types";
import { useDoctor } from "@/lib/useDoctor";
import { cn } from "@/lib/utils";

function greeting(): string {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
}

function StatBoard({ stats }: { stats?: DoctorStats }) {
  const cells: Array<{ label: string; value: number | undefined; tone?: string }> = [
    { label: "Urgent", value: stats?.urgent, tone: stats?.urgent ? "text-alert" : undefined },
    { label: "Waiting for you", value: stats?.waiting },
    { label: "In consult", value: stats?.in_consult },
    { label: "Speaking at the kiosk", value: stats?.speaking },
    { label: "Done today", value: stats?.done_today, tone: "text-done" },
  ];
  return (
    <dl className="grid grid-cols-2 overflow-hidden rounded-[20px] border border-line bg-paper sm:grid-cols-5">
      {cells.map((c, i) => (
        <div key={c.label} className={cn("px-5 py-4", i > 0 && "border-line sm:border-l", i > 1 && "border-t sm:border-t-0")}>
          <dt className="text-[14px] text-ink-muted">{c.label}</dt>
          <dd className={cn("tabular mt-1 text-[34px] font-bold leading-none text-ink", c.tone)}>{c.value ?? "–"}</dd>
        </div>
      ))}
    </dl>
  );
}

function QueueRow({ e }: { e: QueueEntry }) {
  const urgent = e.triage === "red";
  return (
    <li>
      <Link
        to={`/doctor/${e.id}`}
        className={cn(
          "group grid grid-cols-[6px_64px_1fr_auto] items-stretch gap-4 rounded-2xl border bg-paper pr-4 transition-colors hover:border-stamp/40",
          urgent ? "border-alert/40" : "border-line"
        )}
      >
        <span
          aria-hidden="true"
          className={cn("rounded-l-2xl", urgent ? "bg-alert" : e.triage === "amber" ? "bg-marigold" : "bg-line")}
        />
        <div className="flex flex-col justify-center py-4">
          <span className="text-[12px] text-ink-faint">Token</span>
          <span className="tabular text-[24px] font-bold leading-none text-ink">#{e.token_no}</span>
        </div>
        <div className="min-w-0 py-4">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <p lang="hi" className="text-[19px] font-bold text-ink">{e.name ?? "Unnamed"}</p>
            <span className="text-[15px] text-ink-muted">{demographics(e)}</span>
            {urgent && <UrgentStamp />}
            <StatusPill entry={e} />
          </div>
          <p className={cn("mt-1 truncate text-[16px]", urgent ? "font-semibold text-alert" : "text-ink")}>
            {urgent && e.alerts[0] ? e.alerts[0].alert_en : e.chief_complaint_en}
          </p>
          {e.symptoms_en.length > 1 && (
            <p className="mt-0.5 truncate text-[14px] text-ink-muted">Also: {e.symptoms_en.slice(1).join(", ")}</p>
          )}
        </div>
        <div className="flex items-center gap-4 text-[14px] text-ink-muted">
          <span className="hidden items-center gap-1.5 sm:inline-flex">
            <Clock className="h-4 w-4" aria-hidden="true" />
            {e.waiting_min} min
          </span>
          <ChevronRight className="h-5 w-5 text-ink-faint transition-colors group-hover:text-stamp" aria-hidden="true" />
        </div>
      </Link>
    </li>
  );
}

export default function DoctorDashboard() {
  const { doctor } = useDoctor();
  const { data: queue = [], isLoading } = useQuery<QueueEntry[]>({
    queryKey: ["queue"],
    queryFn: () => api.get<QueueEntry[]>("/doctor/queue"),
    refetchInterval: 2500,
  });
  const { data: stats } = useQuery<DoctorStats>({
    queryKey: ["stats"],
    queryFn: () => api.get<DoctorStats>("/doctor/stats"),
    refetchInterval: 5000,
  });
  const { data: completed = [] } = useQuery<QueueEntry[]>({
    queryKey: ["completed"],
    queryFn: () => api.get<QueueEntry[]>("/doctor/completed"),
    refetchInterval: 10000,
  });

  const ready = queue.filter((e) => e.status !== "intake" && e.status !== "follow_up");
  const speaking = queue.filter((e) => e.status === "intake" || e.status === "follow_up");

  return (
    <DoctorShell>
      <main className="mx-auto w-full max-w-[1240px] px-5 py-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-display text-[34px] leading-tight text-ink">
              {greeting()}
              {doctor ? `, ${doctor.name}` : ""}
            </h1>
            <p className="mt-1 text-[17px] text-ink-muted">Urgent patients are listed first. The list updates by itself.</p>
          </div>
        </div>

        <div className="mt-6">
          <StatBoard stats={stats} />
        </div>

        <section className="mt-10" aria-labelledby="q-head">
          <h2 id="q-head" className="text-[20px] font-bold text-ink">
            Ready for you <span className="tabular font-semibold text-ink-faint">{ready.length}</span>
          </h2>
          {isLoading ? (
            <p className="mt-4 text-ink-muted">Loading the queue…</p>
          ) : ready.length === 0 ? (
            <div className="mt-4 rounded-[20px] border border-dashed border-line bg-paper px-8 py-12 text-center">
              <p className="font-display text-[26px] text-ink">No patients waiting</p>
              <p className="mx-auto mt-2 max-w-md text-[17px] text-ink-muted">
                When a patient finishes speaking at the kiosk and presses “send to doctor”, they appear here.
              </p>
              <div className="mt-6 flex flex-wrap justify-center gap-3">
                <Button asChild variant="outline">
                  <Link to="/patient" target="_blank">
                    Open patient kiosk <ExternalLink className="h-4 w-4" aria-hidden="true" />
                  </Link>
                </Button>
                {window.self === window.top && (
                  <Button asChild variant="ghost">
                    <Link to="/demo">Open split-screen demo</Link>
                  </Button>
                )}
              </div>
            </div>
          ) : (
            <ul className="mt-4 flex flex-col gap-2.5">
              {ready.map((e) => (
                <QueueRow key={e.id} e={e} />
              ))}
            </ul>
          )}
        </section>

        {speaking.length > 0 && (
          <section className="mt-10" aria-labelledby="s-head">
            <h2 id="s-head" className="text-[20px] font-bold text-ink">
              Still speaking at the kiosk <span className="tabular font-semibold text-ink-faint">{speaking.length}</span>
            </h2>
            <p className="mt-1 text-[15px] text-ink-muted">You can open them early; danger signs show up here as they are said.</p>
            <ul className="mt-4 flex flex-col gap-2.5 opacity-90">
              {speaking.map((e) => (
                <QueueRow key={e.id} e={e} />
              ))}
            </ul>
          </section>
        )}

        {completed.length > 0 && (
          <section className="mt-10" aria-labelledby="c-head">
            <h2 id="c-head" className="text-[20px] font-bold text-ink">
              Finished in the last 24 hours <span className="tabular font-semibold text-ink-faint">{completed.length}</span>
            </h2>
            <ul className="mt-4 divide-y divide-line overflow-hidden rounded-[20px] border border-line bg-paper">
              {completed.map((e) => (
                <li key={e.id}>
                  <Link to={`/doctor/${e.id}`} className="flex items-center gap-4 px-5 py-3 hover:bg-canvas">
                    <span className="tabular w-12 font-bold text-ink-muted">#{e.token_no}</span>
                    <span lang="hi" className="w-44 truncate font-semibold text-ink">{e.name}</span>
                    <span className="flex-1 truncate text-[15px] text-ink-muted">{e.chief_complaint_en}</span>
                    <StatusPill entry={e} />
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        )}
      </main>
    </DoctorShell>
  );
}
