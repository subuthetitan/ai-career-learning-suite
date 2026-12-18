import { lazy, ComponentType, LazyExoticComponent } from 'react'
import { LayoutDashboard, Mic, Code2, Workflow, Network, Library, FileText, Map, BarChart3, Activity, Settings } from 'lucide-react'

export interface RouteDef {
  path: string; label: string; icon: ComponentType<{ className?: string }>
  component: LazyExoticComponent<ComponentType<any>>
}

/** Registry: each module lives in src/modules/<name>/index.tsx and default-exports its page. Sidebar reads this list. */
export const routes: RouteDef[] = [
  { path: '/', label: 'Overview', icon: LayoutDashboard, component: lazy(() => import('./modules/overview')) },
  { path: '/interviews', label: 'Mock Interviews', icon: Mic, component: lazy(() => import('./modules/interviews')) },
  { path: '/coding', label: 'Coding Arena', icon: Code2, component: lazy(() => import('./modules/coding')) },
  { path: '/algorithms', label: 'Algorithm Studio', icon: Workflow, component: lazy(() => import('./modules/algo')) },
  { path: '/design', label: 'System Design Studio', icon: Network, component: lazy(() => import('./modules/design')) },
  { path: '/library', label: 'Knowledge Library', icon: Library, component: lazy(() => import('./modules/library')) },
  { path: '/resume', label: 'Resume & Projects', icon: FileText, component: lazy(() => import('./modules/resume')) },
  { path: '/roadmap', label: 'Roadmap', icon: Map, component: lazy(() => import('./modules/roadmap')) },
  { path: '/analytics', label: 'Analytics', icon: BarChart3, component: lazy(() => import('./modules/analytics')) },
  { path: '/activity', label: 'Agent Activity', icon: Activity, component: lazy(() => import('./modules/activity')) },
  { path: '/settings', label: 'Settings', icon: Settings, component: lazy(() => import('./modules/settings')) },
]
