import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../lib/api";

export interface Me {
  id: string;
  email: string;
  name: string | null;
  picture_url: string | null;
  working_hours_start: string;  // "HH:MM:SS"
  working_hours_end: string;
  theme: "light" | "dark";
}

const meKey = ["me"] as const;

export function useMe() {
  return useQuery<Me, Error>({
    queryKey: meKey,
    queryFn: () => api<Me>("/api/v1/me"),
  });
}

export function usePatchMe() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Partial<{ working_hours_start: string; working_hours_end: string; theme: "light" | "dark" }>) =>
      api<Me>("/api/v1/me", { method: "PATCH", body: JSON.stringify(data) }),
    onSuccess: (data) => {
      qc.setQueryData(meKey, data);
    },
  });
}
