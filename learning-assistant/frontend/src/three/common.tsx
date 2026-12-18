import { Canvas } from "@react-three/fiber";
import { ReactNode, useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { useReduced } from "../lib3d";

/** CSS rgb triplet variable (e.g. "--teal") to a THREE.Color for the current theme. */
export function cssColor(name: string): THREE.Color {
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim().split(/\s+/).map(Number);
  return new THREE.Color((v[0] || 0) / 255, (v[1] || 0) / 255, (v[2] || 0) / 255);
}

/** Canvas that only renders while on screen and while the tab is visible; capped DPR; static under reduced motion. */
export function Stage({ children, height, camera, label, bare = false }: { children: ReactNode; height: number | string; camera: { position: [number, number, number]; fov?: number }; label: string; bare?: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  const [onScreen, setOn] = useState(true);
  const [tabVisible, setTab] = useState(!document.hidden);
  const reduced = useReduced();
  useEffect(() => {
    const el = ref.current; if (!el) return;
    const io = new IntersectionObserver(([e]) => setOn(e.isIntersecting), { threshold: 0.01 }); io.observe(el);
    const vis = () => setTab(!document.hidden); document.addEventListener("visibilitychange", vis);
    return () => { io.disconnect(); document.removeEventListener("visibilitychange", vis); };
  }, []);
  const live = onScreen && tabVisible && !reduced;
  return (
    <div ref={ref} className={bare ? "relative" : "stage"} style={{ height }} role="img" aria-label={label}>
      <Canvas dpr={[1, 1.5]} frameloop={live ? "always" : "demand"} camera={{ ...camera, fov: camera.fov ?? 45 }} gl={{ alpha: true, antialias: true, powerPreference: "low-power" }}
        onCreated={({ gl }) => gl.setClearColor(0x000000, 0)}>
        {children}
      </Canvas>
    </div>
  );
}
