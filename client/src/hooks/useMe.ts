import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";

export interface Me {
  id: string;
  email: string;
  name: string | null;
  picture_url: string | null;
}

export function useMe() {
  return useQuery<Me, Error>({
    queryKey: ["me"],
    queryFn: () => api<Me>("/api/v1/me"),
  });
}
