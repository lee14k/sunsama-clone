import { Outlet, createFileRoute, redirect } from "@tanstack/react-router";
import { queryClient } from "../lib/queryClient";
import { api, ApiError } from "../lib/api";
import type { Me } from "../hooks/useMe";

export const Route = createFileRoute("/_authed")({
  beforeLoad: async () => {
    try {
      await queryClient.ensureQueryData<Me>({
        queryKey: ["me"],
        queryFn: () => api<Me>("/api/v1/me"),
      });
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        throw redirect({ to: "/login" });
      }
      throw err;
    }
  },
  component: () => <Outlet />,
});
