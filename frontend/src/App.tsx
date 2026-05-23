import { Link, Route, Routes, useLocation } from "react-router-dom";
import ApplicationsList from "./pages/ApplicationsList";
import NewApplication from "./pages/NewApplication";
import ApplicationDetail from "./pages/ApplicationDetail";
import Lenders from "./pages/Lenders";
import LenderDetail from "./pages/LenderDetail";

function NavLink({ to, label }: { to: string; label: string }) {
  const { pathname } = useLocation();
  const active = to === "/" ? pathname === "/" : pathname.startsWith(to);
  return (
    <Link
      to={to}
      className={
        "rounded-md px-3 py-2 text-sm font-medium transition " +
        (active ? "bg-slate-900 text-white" : "text-slate-600 hover:bg-slate-200")
      }
    >
      {label}
    </Link>
  );
}

export default function App() {
  return (
    <div className="min-h-full">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <Link to="/" className="flex items-center gap-2">
            <span className="grid h-8 w-8 place-items-center rounded-lg bg-slate-900 text-sm font-bold text-white">
              LM
            </span>
            <span className="text-base font-semibold text-slate-900">
              Lender Matching Platform
            </span>
          </Link>
          <nav className="flex items-center gap-1">
            <NavLink to="/" label="Applications" />
            <NavLink to="/lenders" label="Lenders &amp; Policies" />
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8">
        <Routes>
          <Route path="/" element={<ApplicationsList />} />
          <Route path="/applications/new" element={<NewApplication />} />
          <Route path="/applications/:id" element={<ApplicationDetail />} />
          <Route path="/lenders" element={<Lenders />} />
          <Route path="/lenders/:id" element={<LenderDetail />} />
        </Routes>
      </main>
    </div>
  );
}
