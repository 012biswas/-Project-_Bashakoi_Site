/** Canvas drawing for the background: drifting roofs, windows and lenses joined by thin lines. */
export type Shape = {
  x: number;
  y: number;
  vx: number;
  vy: number;
  size: number;
  angle: number;
  spin: number;
  kind: "roof" | "window" | "lens";
};

const KINDS = ["roof", "window", "lens"] as const;
const LINK_DISTANCE = 220;

export function createShapes(width: number, height: number): Shape[] {
  const count = Math.min(34, Math.max(10, Math.round((width * height) / 40000)));
  return Array.from({ length: count }, (_, i) => ({
    x: Math.random() * width,
    y: Math.random() * height,
    vx: (Math.random() - 0.5) * 0.25,
    vy: (Math.random() - 0.5) * 0.25,
    size: 10 + Math.random() * 22,
    angle: Math.random() * Math.PI * 2,
    spin: (Math.random() - 0.5) * 0.004,
    kind: KINDS[i % KINDS.length] ?? "roof",
  }));
}

export function step(shapes: Shape[], width: number, height: number) {
  for (const s of shapes) {
    s.x = (s.x + s.vx + width) % width;
    s.y = (s.y + s.vy + height) % height;
    s.angle += s.spin;
  }
}

function outline(ctx: CanvasRenderingContext2D, { kind, size }: Shape) {
  ctx.beginPath();
  if (kind === "roof") {
    ctx.moveTo(-size, size / 2);
    ctx.lineTo(0, -size / 2);
    ctx.lineTo(size, size / 2);
  } else if (kind === "lens") {
    ctx.arc(0, 0, size / 1.6, 0, Math.PI * 2);
    ctx.moveTo(size / 2.2, size / 2.2);
    ctx.lineTo(size, size);
  } else {
    const half = size / 2;
    const pane = half - 2;
    for (const x of [-half, 2]) for (const y of [-half, 2]) ctx.rect(x, y, pane, pane);
  }
  ctx.stroke();
}

export function draw(ctx: CanvasRenderingContext2D, shapes: Shape[], width: number, height: number, color: string) {
  ctx.clearRect(0, 0, width, height);
  ctx.strokeStyle = color;
  ctx.lineWidth = 1;
  shapes.forEach((a, i) => {
    for (const b of shapes.slice(i + 1)) {
      const distance = Math.hypot(a.x - b.x, a.y - b.y);
      if (distance > LINK_DISTANCE) continue;
      ctx.globalAlpha = 0.16 * (1 - distance / LINK_DISTANCE);
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
    }
    ctx.globalAlpha = 0.3;
    ctx.save();
    ctx.translate(a.x, a.y);
    ctx.rotate(a.angle);
    outline(ctx, a);
    ctx.restore();
  });
}
