import {
  DndContext,
  PointerSensor,
  closestCenter,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import {
  SortableContext,
  arrayMove,
  useSortable,
  verticalListSortingStrategy,
} from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { TaskRow } from "./TaskRow";
import type { Channel, ID, Task } from "../lib/types";

interface TaskListProps {
  tasks: Task[];
  channelsById: Record<ID, Channel>;
  onComplete: (id: ID) => void;
  onOpen: (id: ID) => void;
  onReorder: (ids: ID[]) => void;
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

export function TaskList({ tasks, channelsById, onComplete, onOpen, onReorder }: TaskListProps) {
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 5 } }),
  );

  if (tasks.length === 0) {
    return <p className="px-1 py-8 text-center text-sm text-muted">No tasks yet.</p>;
  }

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    if (!over || active.id === over.id) return;
    const ids = tasks.map((t) => t.id);
    const oldIndex = ids.indexOf(String(active.id));
    const newIndex = ids.indexOf(String(over.id));
    onReorder(arrayMove(ids, oldIndex, newIndex));
  };

  return (
    <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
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
    </DndContext>
  );
}
