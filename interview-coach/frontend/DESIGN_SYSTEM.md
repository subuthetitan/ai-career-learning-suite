# FORGE design system (written by D1; D2 please use these)

Fonts (self-hosted, imported in main.tsx): display `font-display` = Space Grotesk Variable (h1-h3 get it automatically), `font-sans` Inter, `font-mono` JetBrains Mono. Use `tnum` class for tabular numerals.

## Tokens (tailwind) - names unchanged, values deepened
bg `#05070D`; `surface-0..3`; `line`, `line-strong`; `ink`, `ink-soft`, `ink-mute` (all >=4.5:1 on surfaces); `accent` (blue, + `-soft`, `-strong`), `emerald`, `warn` (amber), `danger` (rose), new `violet`. Radius `rounded-2xl` = 20px. Shadows `shadow-panel|lift|glow|glow-green`. `bg-grad-accent`.
JS palette for charts/canvas: `import { palette, chartAxis, tooltipStyle } from '@/ui'`.

## CSS classes (index.css)
`.glass` (gradient hairline border, blur), `.glass-hero` (focal tile), `.glass-flat` (inner tiles), `.text-grad` (gradient headline text, sparingly), `.eyebrow` (small caps label), `.shimmer` (skeleton), `.tilt`, `.hairline`, `.prose-forge` (markdown typography incl. tables/blockquote/pre), `.tnum`. App shell already renders the ambient background + starfield; pages need no background.

## Primitives - `@/ui` (src/ui/index.tsx; API backward compatible)
`Panel({title,subtitle,actions,pad,hero,glow,className})`, `Button({variant:primary|secondary|ghost|danger,size:sm|md|lg,loading})`, `Badge({tone:neutral|blue|green|amber|red|violet})`, `Stat({label,value,hint,tone,icon})`, `Skeleton`, `EmptyState`, `EmptyIllustration`, `ErrorState`, `Tabs` (animated pill), `useTab`, `PageHeader({title,subtitle,actions,eyebrow})`, `ProgressBar`, `RingGauge({value 0..1,size,stroke,tone,children})`, `Note`, `masteryTone`, `cx`.
Motion (also exported from `@/ui`): `CountUp`, `Reveal({delay})`, `Tilt`, `Magnetic`, `useInView`, `usePrefersReducedMotion`.

## 3D helpers - `@/ui/three` (import ONLY from React.lazy'd modules)
`SceneCanvas({label,camera,fallback,still,onFail,className})`: Canvas w/ DPR<=1.75, pauses offscreen/hidden tab, WebGL-failure + context-loss fallback (renders `fallback`), demand loop under reduced motion. `SceneBoundary`, `webglOk()`, `Stars`, `GlowSprite` (additive halo), `glowTexture()`.
Pattern: `const Scene = lazy(() => import('./Scene'))` + `<Suspense fallback={<Skeleton/>}>`; always provide a 2D fallback.

## Shell
`src/shell/` (Ambient, CommandPalette) is D1-owned. Ctrl/Cmd+K palette lists routes from `src/routes.tsx`; other modules may register extra palette commands by dispatching nothing - just add routes.
