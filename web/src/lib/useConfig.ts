import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { ConfigResponse } from "@/lib/types";

export const configQuery = {
  queryKey: ["config"],
  queryFn: () => api.get<ConfigResponse>("/config"),
  staleTime: 60_000,
} as const;

export function useConfig() {
  return useQuery<ConfigResponse>(configQuery);
}
