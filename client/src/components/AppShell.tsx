import type { ReactNode } from "react";

interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  return (
    <div className="grid min-h-screen grid-cols-1 md:grid-cols-[200px_1fr] lg:grid-cols-[200px_1fr_280px]">
      <aside
        role="complementary"
        className="hidden border-r border-border bg-surface p-4 md:block"
      >
        <div className="text-sm font-semibold uppercase tracking-wide text-muted">
          Channels
        </div>
        <p className="mt-2 text-sm text-muted">No channels yet.</p>
      </aside>
      <main className="p-6">{children}</main>
      <aside className="hidden border-l border-border bg-surface p-4 lg:block">
        <div className="text-sm font-semibold uppercase tracking-wide text-muted">
          Timeline
        </div>
        <p className="mt-2 text-sm text-muted">No blocks scheduled.</p>
      </aside>
    </div>
  );
}
