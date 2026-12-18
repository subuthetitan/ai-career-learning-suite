import { NavLink, Route, Routes, Navigate, useLocation } from "react-router-dom";
import { MotionConfig, motion } from "framer-motion";
import { Brain, ClipboardCheck, CalendarDays, GitBranch, Home, Info, LineChart, MessageSquare, Moon, Sun, Workflow, Library } from "lucide-react";
import { useApp } from "./store";
import Today from "./pages/Today";
import LibraryPage from "./pages/Library";
import Ask from "./pages/Ask";
import Practice from "./pages/Practice";
import Diagrams from "./pages/Diagrams";
import ConceptMap from "./pages/ConceptMap";
import Plan from "./pages/Plan";
import Progress from "./pages/Progress";
import Agents from "./pages/Agents";
import About from "./pages/About";

const nav = [
  { to: "/", label: "Today", icon: Home }, { to: "/library", label: "Library", icon: Library },
  { to: "/ask", label: "Ask & Tutor", icon: MessageSquare }, { to: "/practice", label: "Practice", icon: ClipboardCheck },
  { to: "/diagrams", label: "Diagrams", icon: Workflow }, { to: "/map", label: "Concept map", icon: GitBranch },
  { to: "/plan", label: "Study plan", icon: CalendarDays }, { to: "/progress", label: "Progress", icon: LineChart },
  { to: "/agents", label: "Agent activity", icon: Brain }, { to: "/about", label: "About", icon: Info },
];

function Logo() {
  return (
    <svg width="38" height="38" viewBox="0 0 40 40" aria-hidden className="shrink-0">
      <rect width="40" height="40" rx="12" fill="rgb(var(--teal))" />
      <path d="M11 26 L20 12 L29 26" stroke="rgb(var(--paper))" strokeWidth="1.8" fill="none" strokeLinejoin="round" opacity=".7" />
      <path d="M11 26 H29" stroke="rgb(var(--paper))" strokeWidth="1.8" opacity=".7" />
      <circle cx="11" cy="26" r="3.2" fill="rgb(var(--paper))" /><circle cx="29" cy="26" r="3.2" fill="rgb(var(--paper))" /><circle cx="20" cy="12" r="3.6" fill="rgb(var(--coral))" />
    </svg>
  );
}

export default function App() {
  const { subjects, subject, setSubject, profiles, profile, setProfile, status, theme, toggleTheme, online } = useApp();
  const loc = useLocation();
  const ai = status?.ai;
  const offline = !ai || ai.mode === "offline";
  return (
    <MotionConfig reducedMotion="user"><div className="bg-ambient flex min-h-full flex-col md:flex-row">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-surface focus:p-2">Skip to content</a>
      <aside className="border-b border-line bg-surface/90 backdrop-blur md:sticky md:top-0 md:h-screen md:w-60 md:shrink-0 md:border-b-0 md:border-r">
        <div className="flex items-center gap-3 px-5 py-4 md:py-6">
          <Logo />
          <div><div className="font-serif text-2xl font-semibold leading-none tracking-tight">Synapse</div><div className="mt-1 text-xs text-muted">Adaptive study studio</div></div>
        </div>
        <nav aria-label="Main" className="flex gap-1 overflow-x-auto px-3 pb-3 md:flex-col md:overflow-visible md:pb-0">
          {nav.map(n => (
            <NavLink key={n.to} to={n.to} end={n.to === "/"} className={({ isActive }) =>
              `relative flex shrink-0 items-center gap-2.5 rounded-xl px-3 py-2 text-sm transition-colors ${isActive ? "font-semibold text-teal" : "text-muted hover:bg-sunk hover:text-ink"}`}>
              {({ isActive }) => <>
                {isActive && <motion.span layoutId="navpill" className="absolute inset-0 -z-0 rounded-xl bg-teal-soft" transition={{ type: "spring", stiffness: 420, damping: 36 }} />}
                <n.icon className="relative h-4 w-4" aria-hidden /><span className="relative">{n.label}</span>
              </>}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto hidden px-5 py-5 text-[11px] leading-snug text-muted md:absolute md:bottom-0 md:block">Local learner profiles are not authentication.</div>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex flex-wrap items-center gap-3 border-b border-line bg-paper/75 px-5 py-2.5 backdrop-blur-md">
          <label className="flex items-center gap-2 text-sm"><span className="text-muted">Subject</span>
            <select className="input !w-auto !py-1" value={subject} onChange={e => setSubject(e.target.value)} aria-label="Subject">
              {subjects.map(s => <option key={s.id} value={s.id}>{s.name}{s.code ? ` (${s.code})` : ""}</option>)}
            </select></label>
          <label className="flex items-center gap-2 text-sm"><span className="text-muted">Profile</span>
            <select className="input !w-auto !py-1" value={profile} onChange={e => setProfile(e.target.value)} aria-label="Learner profile">
              {profiles.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select></label>
          <div className="ml-auto flex items-center gap-2">
            <span className={`chip gap-1.5 ${offline ? "" : "border-teal/50 text-teal"}`} title={ai?.note} data-testid="mode-badge"><span className={`h-1.5 w-1.5 rounded-full ${!online ? "bg-bad" : offline ? "bg-warn" : "bg-good"}`} aria-hidden />
              {!online ? "API unreachable" : offline ? "OFFLINE DEMO MODE" : `LIVE AI: ${ai.provider}`}
            </span>
            <button className="btn btn-quiet !min-h-0 !p-2" onClick={toggleTheme} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}>
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </header>
        {!online && <div role="alert" className="bg-bad/10 p-3 text-sm text-bad">Cannot reach the backend API on port 8102. Start the app with run.bat.</div>}
        {profile === "demo" && <div className="border-b border-line bg-warn/10 px-5 py-1.5 text-xs">Demo learner: progress shown here is <b>synthetic</b> sample data, clearly separate from real use. Switch profile to start fresh.</div>}
        <main id="main" className="mx-auto w-full max-w-6xl flex-1 px-5 py-8 md:px-8">
          <motion.div key={loc.pathname} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.28, ease: "easeOut" }}>
          <Routes location={loc}>
            <Route path="/" element={<Today />} /><Route path="/library" element={<LibraryPage />} />
            <Route path="/ask" element={<Ask />} /><Route path="/practice" element={<Practice />} />
            <Route path="/diagrams" element={<Diagrams />} /><Route path="/map" element={<ConceptMap />} />
            <Route path="/plan" element={<Plan />} /><Route path="/progress" element={<Progress />} />
            <Route path="/agents" element={<Agents />} /><Route path="/about" element={<About />} />
            <Route path="*" element={<Navigate to="/" />} />
          </Routes>
          </motion.div>
        </main>
      </div>
    </div></MotionConfig>
  );
}
