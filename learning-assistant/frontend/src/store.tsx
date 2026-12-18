import { createContext, useCallback, useContext, useEffect, useState, ReactNode } from "react";
import { api } from "./api";

type Ctx = {
  subjects: any[]; subject: string; setSubject: (s: string) => void;
  profiles: any[]; profile: string; setProfile: (p: string) => void;
  status: any; refreshStatus: () => Promise<void>; refreshAll: () => Promise<void>;
  theme: string; toggleTheme: () => void; tick: number; bump: () => void; online: boolean;
};
const C = createContext<Ctx>(null as any);
export const useApp = () => useContext(C);

export function AppProvider({ children }: { children: ReactNode }) {
  const [subjects, setSubjects] = useState<any[]>([]);
  const [profiles, setProfiles] = useState<any[]>([]);
  const [subject, setSubjectS] = useState(localStorage.getItem("subject") || "cn");
  const [profile, setProfileS] = useState(localStorage.getItem("profile") || "demo");
  const [status, setStatus] = useState<any>(null);
  const [online, setOnline] = useState(true);
  const [tick, setTick] = useState(0);
  const [theme, setTheme] = useState(localStorage.getItem("theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));

  useEffect(() => { document.documentElement.dataset.theme = theme; localStorage.setItem("theme", theme); }, [theme]);
  const refreshStatus = useCallback(async () => {
    try { setStatus(await api("/status")); setOnline(true); } catch { setOnline(false); }
  }, []);
  const refreshAll = useCallback(async () => {
    try {
      const [s, p] = await Promise.all([api("/subjects"), api("/profiles")]);
      setSubjects(s); setProfiles(p);
      if (!s.find((x: any) => x.id === localStorage.getItem("subject") || x.id === "cn")) return;
    } catch { setOnline(false); }
    refreshStatus();
  }, [refreshStatus]);
  useEffect(() => { refreshAll(); }, [refreshAll]);
  const setSubject = (s: string) => { localStorage.setItem("subject", s); setSubjectS(s); };
  const setProfile = (p: string) => { localStorage.setItem("profile", p); setProfileS(p); };
  return (
    <C.Provider value={{ subjects, subject, setSubject, profiles, profile, setProfile, status, refreshStatus, refreshAll, theme,
      toggleTheme: () => setTheme(theme === "dark" ? "light" : "dark"), tick, bump: () => setTick(t => t + 1), online }}>
      {children}
    </C.Provider>
  );
}
