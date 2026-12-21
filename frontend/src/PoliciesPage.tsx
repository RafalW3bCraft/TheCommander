import { useState } from "react";
import { POLICIES } from "./policies.generated";
import { SafeMarkdown } from "./SafeMarkdown";

export function Attribution() {
  return (
    <footer className="app-footer">
      <span>Copyright © 2024–2026 RafalW3bCraft · Built by RafalW3bCraft</span>
      <span className="muted">
        MIT licensed · Operational policies require review
      </span>
    </footer>
  );
}

export function PoliciesPage({ standalone = false }: { standalone?: boolean }) {
  const [selectedId, setSelectedId] = useState(POLICIES[0]?.id ?? "");
  const selected =
    POLICIES.find((policy) => policy.id === selectedId) ?? POLICIES[0];
  return (
    <section className="policies-page" aria-label="Policies and legal">
      {standalone && <h1>Policies &amp; legal</h1>}
      <p className="muted policy-status">
        Operational drafts for owner and qualified legal review. They are not
        legal advice and must be reviewed for the operator's jurisdiction,
        providers and deployment model before commercial use.
      </p>
      <div className="policies-layout">
        <nav className="policy-nav" aria-label="Policy documents">
          {POLICIES.map((policy) => (
            <button
              key={policy.id}
              className={
                policy.id === selected?.id
                  ? "policy-link active"
                  : "policy-link"
              }
              aria-current={policy.id === selected?.id ? "true" : undefined}
              onClick={() => setSelectedId(policy.id)}
            >
              {policy.title}
            </button>
          ))}
        </nav>
        {selected && (
          <article className="policy-document" aria-live="polite">
            {selected.updated && (
              <p className="muted policy-updated">
                Last updated: {selected.updated}
              </p>
            )}
            <SafeMarkdown text={selected.markdown} headingBase={2} />
          </article>
        )}
      </div>
    </section>
  );
}
