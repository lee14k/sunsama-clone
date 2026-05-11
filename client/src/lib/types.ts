export type ID = string;
export type IsoDate = string;          // "2026-05-10"
export type IsoTimestamp = string;     // "2026-05-10T15:00:00Z"

export interface Channel {
  id: ID;
  name: string;
  color: string;
  position: string;                    // numeric serialized
  archived_at: IsoTimestamp | null;
  created_at: IsoTimestamp;
}

export interface Subtask {
  id: ID;
  task_id: ID;
  title: string;
  completed: boolean;
  position: string;
  created_at: IsoTimestamp;
}

export interface Task {
  id: ID;
  channel_id: ID | null;
  title: string;
  notes: string;
  estimated_minutes: number | null;
  planned_date: IsoDate | null;
  position: string;
  completed_at: IsoTimestamp | null;
  archived_at: IsoTimestamp | null;
  created_at: IsoTimestamp;
  updated_at: IsoTimestamp;
}

export interface TaskDetail extends Task {
  subtasks: Subtask[];
}

export type TaskListContext = { kind: "date"; date: IsoDate } | { kind: "backlog"; channelId?: ID };
