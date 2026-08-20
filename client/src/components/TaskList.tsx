import { SortableContext, useSortable, verticalListSortingStrategy } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { TaskRow } from "./TaskRow";
import type { Channel, ID, Task } from "../lib/types";

interface TaskListProps {
  tasks: Task[];
  channelsById: Record<ID, Channel>;
  onComplete: (id: ID) => void;
  onOpen: (id: ID) => void;
}

interface SortableTaskRowProps {
  task: Task;
  channelColor: string | null;
  onComplete: (id: ID) => void;
  onOpen: (id: ID) => void;
}

function SortableTaskRow({ task, channelColor, onComplete, onOpen }: SortableTaskRowProps) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: task.id,
  });
  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.5 : 1,
  };
  return (
    <div ref={setNodeRef} style={style}>
      <TaskRow
        task={task}
        channelColor={channelColor}
        onComplete={onComplete}
        onOpen={onOpen}
        dragHandleProps={{ ...attributes, ...listeners }}
      />
    </div>
  );
}

export function TaskList({ tasks, channelsById, onComplete, onOpen }: TaskListProps) {
  if (tasks.length === 0) {
    return <p className="px-1 py-8 text-center text-sm text-muted">No tasks yet.</p>;
  }

  return (
    <SortableContext items={tasks.map((t) => t.id)} strategy={verticalListSortingStrategy}>
      <div className="flex flex-col gap-1">
        {tasks.map((task) => (
          <SortableTaskRow
            key={task.id}
            task={task}
            channelColor={
              task.channel_id ? (channelsById[task.channel_id]?.color ?? null) : null
            }
            onComplete={onComplete}
            onOpen={onOpen}
          />
        ))}
      </div>
    </SortableContext>
  );
}
