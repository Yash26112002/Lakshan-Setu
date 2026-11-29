import { useEffect, useState } from "react";
import { Navigate, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { ApiError } from "@/lib/api";
import { getDoctorToken, setDoctorToken } from "@/lib/auth";
import { signInAsDemo, useDoctor } from "@/lib/useDoctor";

/** Doctor-only pages. ?demo=1 signs in with the demo account (used by /demo). */
export function RequireDoctor({ children }: { children: React.ReactNode }) {
  const location = useLocation();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [autoBusy, setAutoBusy] = useState(false);
  const [demoFailed, setDemoFailed] = useState(false);
  const [, force] = useState(0);
  const { token, error } = useDoctor();
  const wantsDemo = params.get("demo") === "1";

  useEffect(() => {
    if (token || !wantsDemo || autoBusy || demoFailed) return;
    setAutoBusy(true);
    signInAsDemo()
      .then(() => force((n) => n + 1))
      // Switched off (it is, in production): give up once and show the sign-in page. Trying again would repeat the
      // request without end.
      .catch(() => setDemoFailed(true));
  }, [token, wantsDemo, autoBusy, demoFailed]);

  useEffect(() => {
    const onOut = () => {
      setDoctorToken(null);
      navigate(`/doctor/login?next=${encodeURIComponent(location.pathname)}`, { replace: true });
    };
    window.addEventListener("ls:doctor-signed-out", onOut);
    return () => window.removeEventListener("ls:doctor-signed-out", onOut);
  }, [location.pathname, navigate]);

  useEffect(() => {
    if (error instanceof ApiError && error.status === 401) {
      setDoctorToken(null);
      navigate(`/doctor/login?next=${encodeURIComponent(location.pathname)}`, { replace: true });
    }
  }, [error, location.pathname, navigate]);

  if (!getDoctorToken()) {
    if (wantsDemo && !demoFailed) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-canvas text-ink-muted">
          <Loader2 className="mr-3 h-6 w-6 animate-spin" aria-hidden="true" /> Signing in to the demo account
        </div>
      );
    }
    return <Navigate to={`/doctor/login?next=${encodeURIComponent(location.pathname)}`} replace />;
  }
  return <>{children}</>;
}
