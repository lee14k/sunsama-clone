import { Outlet, createFileRoute, redirect } from "@tanstack/react-router";
import { useEffect } from "react";
import { queryClient } from "../lib/queryClient";
import { api, ApiError } from "../lib/api";
import { useMe, type Me } from "../hooks/useMe";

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
  component: AuthedLayout,
});

function AuthedLayout() {
  const me = useMe();

  useEffect(() => {
    if (!me.data?.theme) return;
    document.documentElement.dataset.theme = me.data.theme;
  }, [me.data?.theme]);

  return <Outlet />;
}
