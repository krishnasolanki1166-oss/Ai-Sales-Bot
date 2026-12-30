import { Link, Outlet, useLocation } from "react-router-dom";

const nav = [
  { to: "/", label: "Dashboard" },
  { to: "/outreach", label: "Wire Outreach" },
  { to: "/leads", label: "Leads" },
  { to: "/tasks", label: "Tasks" },
  { to: "/analytics", label: "Analytics" },
  { to: "/settings", label: "Settings" },
];

export function Layout() {
  const { pathname } = useLocation();

  return (
    <div className="min-h-screen flex">
      <aside className="w-56 shrink-0 border-r border-ghost-800 bg-ghost-900/80 flex flex-col">
        <div className="p-5 border-b border-ghost-800">
          <h1 className="text-lg font-semibold text-white tracking-tight">
            Ghost Operator
          </h1>
          <p className="text-xs text-ghost-400 mt-0.5">Lead Outreach Agent</p>
        </div>
        <nav className="flex-1 p-3 space-y-0.5">
          {nav.map((item) => {
            const active =
              item.to === "/"
                ? pathname === "/"
                : pathname.startsWith(item.to);
            return (
              <Link
                key={item.to}
                to={item.to}
                className={`block px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? "bg-accent/20 text-accent-hover"
                    : "text-ghost-400 hover:text-ghost-200 hover:bg-ghost-800"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
        <p className="p-4 text-[10px] text-ghost-600 leading-relaxed">
          Consent-based outreach only. No auto-dial or unsolicited contact.
        </p>
      </aside>
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  );
}
