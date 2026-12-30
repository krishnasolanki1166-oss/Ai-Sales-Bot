const colors: Record<string, string> = {
  new: "bg-blue-500/20 text-blue-300",
  contacted: "bg-amber-500/20 text-amber-300",
  engaged: "bg-emerald-500/20 text-emerald-300",
  closed: "bg-ghost-600/40 text-ghost-400",
  open: "bg-violet-500/20 text-violet-300",
  completed: "bg-ghost-600/40 text-ghost-400",
  pending_review: "bg-amber-500/20 text-amber-300",
  sent: "bg-emerald-500/20 text-emerald-300",
};

export function StatusBadge({ status }: { status: string }) {
  return (
    <span
      className={`inline-flex px-2 py-0.5 rounded text-xs font-medium capitalize ${
        colors[status] || "bg-ghost-700 text-ghost-300"
      }`}
    >
      {status.replace(/_/g, " ")}
    </span>
  );
}
