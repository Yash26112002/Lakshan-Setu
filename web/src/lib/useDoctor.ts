import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback } from "react";
import { api } from "./api";
import { getDoctorToken, setDoctorToken } from "./auth";
import type { AuthResponse, Doctor } from "./types";

export function useDoctor() {
  const token = getDoctorToken();
  const queryClient = useQueryClient();
  const q = useQuery<Doctor>({
    queryKey: ["me", token],
    queryFn: () => api.get<Doctor>("/auth/doctor/me"),
    enabled: !!token,
    staleTime: 5 * 60_000,
    retry: false,
  });

  const signOut = useCallback(async () => {
    try {
      await api.post("/auth/doctor/logout");
    } catch {
      /* already signed out */
    }
    setDoctorToken(null);
    queryClient.clear();
  }, [queryClient]);

  return { token, doctor: q.data, loading: !!token && q.isLoading, error: q.error, signOut };
}

export async function signInWith(email: string, password: string): Promise<AuthResponse> {
  const res = await api.post<AuthResponse>("/auth/doctor/login", { email, password });
  setDoctorToken(res.token);
  return res;
}

export async function signInAsDemo(): Promise<AuthResponse> {
  const demo = await api.get<{ enabled: boolean; email: string; password: string }>("/auth/doctor/demo");
  if (!demo.enabled) throw new Error("The demo account is switched off on this server.");
  return signInWith(demo.email, demo.password);
}
