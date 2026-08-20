import { useDroppable } from "@dnd-kit/core";
import type { Channel, ID, IsoDate, Task, TimeBlock } from "../lib/types";

interface TimelineProps {
  date: IsoDate;
  workingHoursStart: string;  // "HH:MM:SS"
  workingHoursEnd: string;
  blocks: TimeBlock[];
  tasksById: Record<ID, Task>;
  channelsById: Record<ID, Channel>;
  onCreateAdHoc: (start: Date) => void;
  onDeleteBlock: (id: ID) => void;
}

const SLOT_HEIGHT_PX = 12;       // pixels per 15-min slot
const SLOTS_PER_HOUR = 4;
const PIXELS_PER_HOUR = SLOT_HEIGHT_PX * SLOTS_PER_HOUR;  // 48px

function parseTimeOfDay(hhmmss: string): { hours: number; minutes: number } {
  const [h, m] = hhmmss.split(":").map((n) => parseInt(n, 10));
  return { hours: h, minutes: m };
}

function localDateAt(date: IsoDate, hours: number, minutes: number): Date {
  const [y, mo, d] = date.split("-").map((n) => parseInt(n, 10));
  return new Date(y, mo - 1, d, hours, minutes, 0, 0);
}

function blockTopPx(blockStart: Date, gridStart: Date): number {
  const diffMinutes = (blockStart.getTime() - gridStart.getTime()) / 60000;
  return (diffMinutes / 60) * PIXELS_PER_HOUR;
}

function blockHeightPx(start: Date, end: Date): number {
  const minutes = (end.getTime() - start.getTime()) / 60000;
  return Math.max(SLOT_HEIGHT_PX, (minutes / 60) * PIXELS_PER_HOUR);
}

interface TimelineSlotProps {
  slotStart: Date;
  top: number;
  height: number;
  onCreateAdHoc: (start: Date) => void;
}

function TimelineSlot({ slotStart, top, height, onCreateAdHoc }: TimelineSlotProps) {
  const droppableId = `timeline:${slotStart.toISOString()}`;
  const { setNodeRef, isOver } = useDroppable({
    id: droppableId,
    data: { kind: "timeline-slot", slotStart },
  });
  return (
    <button
      ref={setNodeRef}
      type="button"
      aria-label={`Add block at ${slotStart.toLocaleTimeString()}`}
      onClick={() => onCreateAdHoc(slotStart)}
      className={`absolute left-14 right-2 cursor-pointer ${
        isOver ? "bg-accent/30" : "opacity-0 hover:bg-bg/50 hover:opacity-100"
      }`}
      style={{ top: `${top}px`, height: `${height}px` }}
    />
  );
}

export function Timeline({
  date,
  workingHoursStart,
  workingHoursEnd,
  blocks,
  tasksById,
  channelsById,
  onCreateAdHoc,
  onDeleteBlock,
}: TimelineProps) {
  const startTOD = parseTimeOfDay(workingHoursStart);
  const endTOD = parseTimeOfDay(workingHoursEnd);
  const padHours = 1;  // 1h before/after working window
  const gridStartHour = Math.max(0, startTOD.hours - padHours);
  const gridEndHour = Math.min(24, endTOD.hours + padHours + 1);  // include the end label
  const gridStart = localDateAt(date, gridStartHour, 0);
  const totalHours = gridEndHour - gridStartHour;
  const heightPx = totalHours * PIXELS_PER_HOUR;

  return (
    <div className="relative" style={{ height: `${heightPx}px` }}>
      {Array.from({ length: totalHours + 1 }, (_, i) => {
        const hour = gridStartHour + i;
        const top = i * PIXELS_PER_HOUR;
        return (
          <div key={hour} className="absolute left-0 right-0 flex items-start gap-2 border-t border-border" style={{ top: `${top}px` }}>
            <span className="-mt-2 w-12 text-right font-mono text-[10px] text-muted">{hour}:00</span>
          </div>
        );
      })}

      {/* Click-to-add / drop-to-create slots */}
      {Array.from({ length: totalHours * SLOTS_PER_HOUR }, (_, i) => {
        const minutesFromStart = i * 15;
        const slotStart = new Date(gridStart.getTime() + minutesFromStart * 60000);
        const top = i * SLOT_HEIGHT_PX;
        return (
          <TimelineSlot
            key={i}
            slotStart={slotStart}
            top={top}
            height={SLOT_HEIGHT_PX}
            onCreateAdHoc={onCreateAdHoc}
          />
        );
      })}

      {/* Blocks */}
      {blocks.map((block) => {
        const start = new Date(block.start_at);
        const end = new Date(block.end_at);
        const top = blockTopPx(start, gridStart);
        const height = blockHeightPx(start, end);
        const task = block.task_id ? tasksById[block.task_id] : null;
        const channel = task?.channel_id ? channelsById[task.channel_id] : null;
        const label = task?.title ?? block.title ?? "Untitled";
        return (
          <div
            key={block.id}
            className="absolute left-14 right-2 overflow-hidden rounded border border-border bg-surface px-2 py-1 text-xs shadow-sm"
            style={{ top: `${top}px`, height: `${height}px`, borderLeft: channel ? `3px solid ${channel.color}` : undefined }}
          >
            <div className="flex items-start justify-between gap-1">
              <span className="truncate">{label}</span>
              <button
                type="button"
                onClick={() => onDeleteBlock(block.id)}
                aria-label="Delete block"
                className="text-muted hover:text-red-600"
              >
                ×
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
}
