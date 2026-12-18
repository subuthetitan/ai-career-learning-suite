import { Component, ReactNode, Suspense, useEffect, useState } from "react";

/** Cheap capability check that does not load three. */
export function webglAvailable(): boolean {
  try {
    const c = document.createElement("canvas");
    return !!(c.getContext("webgl2") || c.getContext("webgl"));
  } catch { return false; }
}
export const prefersReducedMotion = () => typeof matchMedia !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches;
export function useCan3D() {
  const [ok] = useState(() => webglAvailable());
  return ok;
}
export function useReduced() {
  const [r, setR] = useState(prefersReducedMotion());
  useEffect(() => {
    const m = matchMedia("(prefers-reduced-motion: reduce)"); const f = () => setR(m.matches);
    m.addEventListener("change", f); return () => m.removeEventListener("change", f);
  }, []);
  return r;
}

class Boundary extends Component<{ fallback: ReactNode; children: ReactNode }, { bad: boolean }> {
  state = { bad: false };
  static getDerivedStateFromError() { return { bad: true }; }
  componentDidCatch() { /* WebGL failure: show the 2D fallback */ }
  render() { return this.state.bad ? this.props.fallback : this.props.children; }
}

/** Wrap a lazily loaded 3D scene: suspense skeleton + graceful 2D fallback on any failure. */
export function Safe3D({ children, fallback, height }: { children: ReactNode; fallback: ReactNode; height: number | string }) {
  const can = useCan3D();
  if (!can) return <>{fallback}</>;
  return (
    <Boundary fallback={fallback}>
      <Suspense fallback={<div className="shimmer rounded-3xl" style={{ height }} role="status" aria-label="Loading 3D view" />}>{children}</Suspense>
    </Boundary>
  );
}
