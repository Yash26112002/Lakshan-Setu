import { Link, NavLink, useNavigate } from "react-router-dom";
import { ExternalLink, LogOut } from "lucide-react";
import { Avatar } from "@/components/Avatar";
import { Logo } from "@/components/brand/Logo";
import { ModeBadge } from "@/components/ModeBadge";
import { useDoctor } from "@/lib/useDoctor";
import { cn } from "@/lib/utils";

export function DoctorShell({ children, wide = false }: { children: React.ReactNode; wide?: boolean }) {
  const { doctor, signOut } = useDoctor();
  const navigate = useNavigate();

  return (
    <div className="flex min-h-screen flex-col bg-canvas">
      <header className="sticky top-0 z-30 border-b border-line bg-paper">
        <div className={cn("mx-auto flex h-16 items-center justify-between gap-4 px-5", wide ? "max-w-none" : "max-w-[1240px]")}>
          <div className="flex items-center gap-6">
            <Logo to="/doctor" />
            <nav aria-label="Doctor" className="hidden items-center gap-1 md:flex">
              <NavLink
                to="/doctor"
                end
                className={({ isActive }) =>
                  cn(
                    "rounded-lg px-3 py-1.5 text-[15px] font-semibold",
                    isActive ? "bg-stamp-soft text-stamp" : "text-ink-muted hover:text-ink"
                  )
                }
              >
                Patients
              </NavLink>
              <Link
                to="/patient"
                target="_blank"
                className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[15px] font-semibold text-ink-muted hover:text-ink"
              >
                Open patient kiosk <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </nav>
          </div>
          <div className="flex items-center gap-3">
            <ModeBadge className="hidden sm:inline-flex" />
            {doctor && (
              <div className="flex items-center gap-2.5 border-l border-line pl-3">
                <Avatar name={doctor.name} className="h-9 w-9 text-[13px]" />
                <div className="hidden leading-tight lg:block">
                  <p className="text-[15px] font-semibold text-ink">{doctor.name}</p>
                  <p className="max-w-[220px] truncate text-[13px] text-ink-muted">{doctor.clinic || doctor.specialty}</p>
                </div>
                <button
                  type="button"
                  onClick={async () => {
                    await signOut();
                    navigate("/doctor/login", { replace: true });
                  }}
                  aria-label="Sign out"
                  title="Sign out"
                  className="ml-1 inline-flex h-9 w-9 items-center justify-center rounded-lg text-ink-muted hover:bg-canvas hover:text-ink"
                >
                  <LogOut className="h-4 w-4" />
                </button>
              </div>
            )}
          </div>
        </div>
      </header>
      {children}
    </div>
  );
}
