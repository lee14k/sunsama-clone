import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider, createRouter } from "@tanstack/react-router";
import "./styles.css";
import { queryClient } from "./lib/queryClient";
import { routeTree } from "./routeTree.gen";
import { QuickAdd } from "./components/QuickAdd";
import { FocusBarContainer } from "./components/FocusBar";

const router = createRouter({ routeTree, defaultPreload: "intent" });

declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router;
  }
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
      <QuickAdd />
      <FocusBarContainer />
    </QueryClientProvider>
  </StrictMode>,
);
