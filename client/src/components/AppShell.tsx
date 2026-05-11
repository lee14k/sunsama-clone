import type { ReactNode } from "react";

interface AppShellProps {
  sidebar?: ReactNode;
  right?: ReactNode;
  children: ReactNode;
}

export function AppShell({ sidebar, right, children }: AppShellProps) {
  return (
    <div className="grid min-h-screen grid-cols-1 md:grid-cols-[220px_1fr] lg:grid-cols-[220px_1fr_280px]">
      <aside role="complementary" aria-label="Sidebar" className="hidden border-r border-border bg-surface md:block">
        {sidebar}
      </aside>
      <main className="overflow-y-auto p-6">{children}</main>
      <aside role="complementary" aria-label="Right panel" className="hidden border-l border-border bg-surface lg:block">
        {right}
      </aside>
    </div>
  );
}
