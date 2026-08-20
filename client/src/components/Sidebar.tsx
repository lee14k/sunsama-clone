import { Link } from "@tanstack/react-router";
import type { Channel } from "../lib/types";

interface SidebarProps {
  channels: Channel[];
  backlogCount: number;
}

export function Sidebar({ channels, backlogCount }: SidebarProps) {
  return (
    <nav className="flex h-full flex-col gap-6 p-4 text-sm">
      <div>
        <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Views</div>
        <ul className="flex flex-col gap-1">
          <li>
            <Link to="/today" className="block rounded px-2 py-1 hover:bg-bg" activeProps={{ className: "bg-bg font-medium" }}>
              Today
            </Link>
          </li>
          <li>
            <a href="/backlog" className="flex items-center justify-between rounded px-2 py-1 hover:bg-bg">
              <span>Backlog</span>
              {backlogCount > 0 && <span className="font-mono text-xs text-muted">{backlogCount}</span>}
            </a>
          </li>
          <li>
            <a href="/channels" className="block rounded px-2 py-1 hover:bg-bg">
              Channels
            </a>
          </li>
          <li>
            <a href="/settings" className="block rounded px-2 py-1 hover:bg-bg">Settings</a>
          </li>
        </ul>
      </div>

      <div>
        <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Channels</div>
        {channels.length === 0 ? (
          <p className="px-2 text-xs text-muted">No channels yet.</p>
        ) : (
          <ul className="flex flex-col gap-1">
            {channels.map((channel) => (
              <li key={channel.id} className="flex items-center gap-2 px-2 py-1 text-sm">
                <span className="h-3 w-3 shrink-0 rounded-full" style={{ backgroundColor: channel.color }} aria-hidden />
                <span className="truncate">{channel.name}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </nav>
  );
}
