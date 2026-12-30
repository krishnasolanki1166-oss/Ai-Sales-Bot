interface StatCardProps {
  label: string;
  value: string | number;
  hint?: string;
}

export function StatCard({ label, value, hint }: StatCardProps) {
  return (
    <div className="rounded-xl border border-ghost-800 bg-ghost-900/60 p-5">
      <p className="text-xs font-medium uppercase tracking-wider text-ghost-400">
        {label}
      </p>
      <p className="mt-2 text-3xl font-semibold text-white">{value}</p>
      {hint && <p className="mt-1 text-xs text-ghost-500">{hint}</p>}
    </div>
  );
}
