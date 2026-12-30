import { useEffect, useState } from "react";
import { api } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import type { FollowUpTask } from "../types";

export function Tasks() {
  const [tasks, setTasks] = useState<FollowUpTask[]>([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [filter, setFilter] = useState<"open" | "completed" | "">("open");

  const load = () => {
    api.tasks.list(filter ? { status: filter } : undefined).then(setTasks);
  };

  useEffect(() => {
    load();
  }, [filter]);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    await api.tasks.create({ title, description });
    setTitle("");
    setDescription("");
    load();
  };

  const complete = async (id: number) => {
    await api.tasks.update(id, { status: "completed" });
    load();
  };

  return (
    <div className="p-8 max-w-3xl">
      <header className="mb-6">
        <h2 className="text-2xl font-semibold text-white">Follow-up tasks</h2>
        <p className="text-ghost-400 text-sm mt-1">Manage outreach follow-ups</p>
      </header>

      <form onSubmit={create} className="mb-8 p-5 rounded-xl border border-ghost-800 bg-ghost-900/40 space-y-3">
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Task title"
          className="w-full px-3 py-2 rounded-lg bg-ghost-800 border border-ghost-700 text-sm"
        />
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Description (optional)"
          rows={2}
          className="w-full px-3 py-2 rounded-lg bg-ghost-800 border border-ghost-700 text-sm"
        />
        <button
          type="submit"
          className="px-4 py-2 text-sm rounded-lg bg-accent text-white hover:bg-accent-hover"
        >
          Add task
        </button>
      </form>

      <div className="flex gap-2 mb-4">
        {(["open", "completed", ""] as const).map((f) => (
          <button
            key={f || "all"}
            onClick={() => setFilter(f)}
            className={`px-3 py-1 text-xs rounded-lg ${
              filter === f ? "bg-accent/30 text-accent-hover" : "bg-ghost-800 text-ghost-400"
            }`}
          >
            {f || "All"}
          </button>
        ))}
      </div>

      <ul className="space-y-3">
        {tasks.map((task) => (
          <li
            key={task.id}
            className="p-4 rounded-xl border border-ghost-800 bg-ghost-900/40 flex items-start justify-between gap-4"
          >
            <div>
              <p className="font-medium text-ghost-200">{task.title}</p>
              {task.description && (
                <p className="text-sm text-ghost-500 mt-1">{task.description}</p>
              )}
              {task.due_at && (
                <p className="text-xs text-ghost-600 mt-2">
                  Due {new Date(task.due_at).toLocaleDateString()}
                </p>
              )}
            </div>
            <div className="flex items-center gap-2 shrink-0">
              <StatusBadge status={task.status} />
              {task.status === "open" && (
                <button
                  onClick={() => complete(task.id)}
                  className="text-xs px-2 py-1 rounded bg-ghost-700 hover:bg-ghost-600"
                >
                  Done
                </button>
              )}
            </div>
          </li>
        ))}
      </ul>
      {tasks.length === 0 && (
        <p className="text-ghost-500 text-sm">No tasks in this view.</p>
      )}
    </div>
  );
}
