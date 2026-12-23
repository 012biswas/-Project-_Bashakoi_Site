import { useEffect, useRef } from "react";

import { createShapes, draw, step } from "@/shared/components/geometry";
import { useMediaQuery } from "@/shared/hooks/useMediaQuery";
import { useTheme } from "@/shared/hooks/useTheme";

/** Decorative only. Holds still for people who prefer reduced motion. */
export function GeometricBackground() {
  const ref = useRef<HTMLCanvasElement>(null);
  const { resolved } = useTheme();
  const still = useMediaQuery("(prefers-reduced-motion: reduce)");

  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    let frame = 0;
    let shapes = createShapes(window.innerWidth, window.innerHeight);
    const color = () => getComputedStyle(document.documentElement).getPropertyValue("--color-primary").trim();
    let stroke = color();

    const paint = () => {
      stroke ||= color();
      draw(ctx, shapes, window.innerWidth, window.innerHeight, stroke);
    };
    const resize = () => {
      const ratio = window.devicePixelRatio || 1;
      canvas.width = window.innerWidth * ratio;
      canvas.height = window.innerHeight * ratio;
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      shapes = createShapes(window.innerWidth, window.innerHeight);
      paint();
    };
    const loop = () => {
      step(shapes, window.innerWidth, window.innerHeight);
      paint();
      frame = requestAnimationFrame(loop);
    };

    // Wait a frame so the theme attribute has been applied before reading its colour.
    const start = requestAnimationFrame(() => {
      stroke = color();
      resize();
      if (!still) loop();
    });
    window.addEventListener("resize", resize);
    return () => {
      cancelAnimationFrame(start);
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", resize);
    };
  }, [resolved, still]);

  return <canvas ref={ref} aria-hidden className="pointer-events-none fixed inset-0 -z-10 h-full w-full" />;
}
