import type { Entity } from "../types";

interface EntitiesGridProps {
  entities: Entity[];
}

const LABEL_META: Record<string, { color: string; bg: string; display: string }> = {
  ORG:     { color: "var(--color-accent)",   bg: "var(--color-accent-dim)",   display: "Organization" },
  PERSON:  { color: "var(--color-success)",  bg: "oklch(0.18 0.06 140)",      display: "Person" },
  GPE:     { color: "var(--color-low)",      bg: "var(--color-low-dim)",      display: "Place" },
  PRODUCT: { color: "var(--color-medium)",   bg: "var(--color-medium-dim)",   display: "Product" },
  MONEY:   { color: "var(--color-high)",     bg: "var(--color-high-dim)",     display: "Money" },
  DATE:    { color: "var(--color-muted)",    bg: "var(--color-elevated)",     display: "Date" },
  TIME:    { color: "var(--color-muted)",    bg: "var(--color-elevated)",     display: "Time" },
};

function getLabel(label: string) {
  return LABEL_META[label] ?? {
    color: "var(--color-muted)",
    bg: "var(--color-elevated)",
    display: label,
  };
}

export function EntitiesGrid({ entities }: EntitiesGridProps) {
  if (entities.length === 0) {
    return (
      <div
        style={{
          padding: "1.5rem",
          textAlign: "center",
          color: "var(--color-faint)",
          fontSize: "0.8rem",
          fontFamily: "var(--font-mono)",
        }}
      >
        No entities extracted
      </div>
    );
  }

  // Group by label
  const grouped: Record<string, Entity[]> = {};
  for (const e of entities) {
    if (!grouped[e.label]) grouped[e.label] = [];
    grouped[e.label].push(e);
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      {Object.entries(grouped).map(([label, items]) => {
        const meta = getLabel(label);
        return (
          <div key={label}>
            <div
              style={{
                fontSize: "0.62rem",
                letterSpacing: "0.1em",
                textTransform: "uppercase",
                color: meta.color,
                fontFamily: "var(--font-mono)",
                marginBottom: "0.5rem",
              }}
            >
              {meta.display}
              <span style={{ color: "var(--color-faint)", marginLeft: "0.4rem" }}>
                ×{items.length}
              </span>
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
              {items.map((e, i) => (
                <div
                  key={i}
                  title={e.context}
                  style={{
                    padding: "0.25rem 0.6rem",
                    background: meta.bg,
                    border: `1px solid ${meta.color}30`,
                    borderRadius: "4px",
                    fontSize: "0.75rem",
                    color: meta.color,
                    fontFamily: "var(--font-mono)",
                    cursor: e.context ? "help" : "default",
                    display: "flex",
                    alignItems: "center",
                    gap: "0.35rem",
                  }}
                >
                  {e.text}
                  {e.frequency > 1 && (
                    <span
                      style={{
                        fontSize: "0.58rem",
                        opacity: 0.7,
                      }}
                    >
                      ×{e.frequency}
                    </span>
                  )}
                </div>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}
