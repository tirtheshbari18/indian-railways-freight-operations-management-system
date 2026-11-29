import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  BarChart3,
  Building2,
  CalendarClock,
  ClipboardList,
  FileSpreadsheet,
  GitBranch,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  PackageSearch,
  Radio,
  ShieldCheck,
  Sun,
  TrainFront,
  Truck,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../lib/auth";
import { useTheme } from "../lib/theme";
import { DemoDisclaimerBanner } from "./DemoDisclaimerBanner";

export function Layout() {
  const { user, logout, hasRole } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems = [
    { to: "/", label: "Freight Dashboard", icon: LayoutDashboard, show: true },
    { to: "/locomotives", label: "Locomotive Management", icon: TrainFront, show: true },
    { to: "/wagons-master", label: "Wagon Management", icon: Truck, show: true },
    { to: "/rake-builder", label: "Rake Formation Builder", icon: Layers, show: true },
    { to: "/dfc-network", label: "DFC Network Operations", icon: GitBranch, show: true },
    { to: "/tracking", label: "Live Freight Tracking", icon: Radio, show: true },
    { to: "/scheduling", label: "Freight Scheduling", icon: CalendarClock, show: true },
    { to: "/consignments", label: "Consignments & Search", icon: PackageSearch, show: true },
    { to: "/terminals", label: "Goods & Terminals", icon: Building2, show: true },
    { to: "/analytics", label: "Analytics & Reports", icon: BarChart3, show: true },
    { to: "/imports-reports", label: "Imports & Exports", icon: FileSpreadsheet, show: true },
    {
      to: "/audit-logs",
      label: "Audit Logs",
      icon: ClipboardList,
      show: hasRole("ADMIN", "AUDITOR"),
    },
    {
      to: "/admin/users",
      label: "Administration",
      icon: Users,
      show: hasRole("ADMIN"),
    },
  ].filter((item) => item.show);

  const sidebarContent = (
    <div className="flex h-full flex-col bg-slate-900 text-slate-100">
      <div className="px-4 py-4 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="h-9 w-9 rounded-lg bg-sky-600 flex items-center justify-center font-bold text-white shadow-sm">
            IR
          </div>
          <div>
            <div className="text-xs font-bold tracking-tight text-white">
              INDIAN RAILWAYS – FREIGHT
            </div>
            <div className="text-[10px] text-slate-400">FOIS / DFC Control Prototype</div>
          </div>
        </div>
        <button
          type="button"
          onClick={toggleTheme}
          aria-label="Toggle dark or light mode"
          className="rounded-lg p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white"
        >
          {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </button>
      </div>

      <nav className="flex-1 space-y-0.5 px-2.5 py-3 overflow-y-auto">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition-colors ${
                  isActive
                    ? "bg-sky-600 text-white"
                    : "text-slate-300 hover:bg-slate-800 hover:text-white"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="border-t border-slate-800 p-3.5 text-xs">
        <div className="flex items-center gap-2 text-slate-300 mb-1">
          <ShieldCheck className="h-4 w-4 text-emerald-400 shrink-0" />
          <span className="font-semibold truncate">{user?.full_name}</span>
        </div>
        <div className="text-[11px] text-slate-400 mb-3">
          Role: <span className="text-sky-300 font-semibold">{user?.role}</span>
        </div>
        <button
          type="button"
          onClick={logout}
          className="w-full flex items-center justify-center gap-2 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-slate-950 dark:text-slate-100">
      <aside className="hidden lg:block w-64 shrink-0 border-r border-slate-200 dark:border-slate-800">
        <div className="sticky top-0 h-screen">{sidebarContent}</div>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-64 h-full shadow-xl">{sidebarContent}</div>
          <div className="flex-1 bg-slate-950/50" onClick={() => setMobileOpen(false)} />
          <button
            type="button"
            aria-label="Close navigation"
            onClick={() => setMobileOpen(false)}
            className="absolute top-3 right-3 rounded-full bg-white p-2 text-slate-800 shadow"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <DemoDisclaimerBanner />
        <header className="lg:hidden bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800 px-4 py-2.5 flex items-center justify-between">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 dark:border-slate-700 px-2.5 py-1.5 text-sm font-medium text-slate-700 dark:text-slate-200"
          >
            <Menu className="h-4 w-4" />
            Menu
          </button>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggleTheme}
              className="rounded-lg border border-slate-300 dark:border-slate-700 p-1.5"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <span className="text-xs font-semibold text-slate-600 dark:text-slate-300">
              {user?.role}
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
