import { typeMeta } from "../../utils/memoryMeta";
import type { MemoryStatus } from "../../types/memory";

export function TypeGlyph({ type, size = 16 }: { type: string; size?: number }) {
  const m = typeMeta(type);
  const Icon = m.icon;
  return (
    <span className={`glyph tone-${m.tone}`} title={m.label}>
      <Icon size={size} aria-hidden />
      <span className="sr-only">{m.label}</span>
    </span>
  );
}

export function TypeLabel({ type }: { type: string }) {
  const m = typeMeta(type);
  const Icon = m.icon;
  return (
    <span className={`type-label tone-${m.tone}`}>
      <Icon size={14} aria-hidden /> {m.label}
    </span>
  );
}

export function StatusPill({ status }: { status: MemoryStatus | string }) {
  return <span className={`pill pill-${status}`}>{status}</span>;
}
