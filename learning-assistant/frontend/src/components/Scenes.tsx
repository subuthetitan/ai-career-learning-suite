import { lazy } from "react";
export const Galaxy = lazy(() => import("../three/Galaxy"));
export const Protocol3D = lazy(() => import("../three/Protocol"));
export const Bits3D = lazy(() => import("../three/Bits"));
export const Hero3D = lazy(() => import("../three/Hero"));
export const Tower3D = lazy(() => import("../three/Tower"));
export const Window3D = lazy(() => import("../three/Window"));
export const preloadScenes = () => { import("../three/Galaxy"); import("../three/Hero"); };
