import type { Memory } from "../../types/memory";
import { BANDS, typeMeta } from "../../utils/memoryMeta";
import { byNewest } from "../../utils/format";
import { Ledger } from "./RecordRow";
import { EmptyState } from "../common/States";

/** Groups real search results into the four bands from the brief. No scoring, no ranking claims. */
export function Findings({ results, query }: { results: Memory[]; query: string }) {
  if (results.length === 0) {
    return (
      <EmptyState title="No records match this search" action={{ to: "/memories/new", label: "Save a memory" }}>
        The backend found nothing for “{query}”. Try the error text, a file name or a tag. If this is new ground,
        save what you learn so the next agent finds it.
      </EmptyState>
    );
  }
  return (
    <div className="findings">
      <p className="muted small">
        {results.length} {results.length === 1 ? "record" : "records"} from the backend for “{query}”.
      </p>
      {BANDS.map((band) => {
        const items = results.filter((m) => typeMeta(m.memory_type).band === band.key).sort(byNewest);
        if (items.length === 0) return null;
        return (
          <section key={band.key} className={`band band-${band.key}`} aria-labelledby={`band-${band.key}`}>
            <header className="band-head">
              <h2 id={`band-${band.key}`}>{band.title}</h2>
              <span className="muted small">{band.hint}</span>
              <span className="count mono">{items.length}</span>
            </header>
            <Ledger memories={items} />
          </section>
        );
      })}
    </div>
  );
}
