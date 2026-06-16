import { useState, useRef, Fragment } from "react";
import { JARGON, JARGON_TERMS } from "../lib/jargon";

function escapeRegExp(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

// One regex that matches any known term as a whole word.
const TERM_RE = new RegExp(
  `\\b(${JARGON_TERMS.map(escapeRegExp).join("|")})\\b`,
  "g"
);

function Term({ term }) {
  const [open, setOpen] = useState(false);
  const def = JARGON[term] || JARGON[term.toUpperCase()];
  const wrapRef = useRef(null);

  return (
    <span
      ref={wrapRef}
      className="relative inline-block"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
      onFocus={() => setOpen(true)}
      onBlur={() => setOpen(false)}
      tabIndex={0}
    >
      <span className="cursor-help border-b border-dotted border-ink-400 text-ink-900">
        {term}
      </span>
      {open && def && (
        <span
          role="tooltip"
          className="pointer-events-none absolute bottom-full left-1/2 z-30 mb-2 w-64 -translate-x-1/2 rounded-md bg-ink-900 px-3 py-2 text-left text-xs font-normal not-italic leading-relaxed text-paper-50 shadow-subtle"
        >
          <span className="mb-0.5 block font-mono text-[11px] font-semibold uppercase tracking-wide text-honey-500">
            {term}
          </span>
          {def}
          <span className="absolute left-1/2 top-full h-2 w-2 -translate-x-1/2 -translate-y-1 rotate-45 bg-ink-900" />
        </span>
      )}
    </span>
  );
}

/**
 * Wraps any known jargon terms in plain text with a dotted underline +
 * hover tooltip. Used inside rendered markdown text nodes.
 */
export default function JargonText({ children }) {
  if (typeof children !== "string") return children;

  const parts = [];
  let lastIndex = 0;
  let match;
  TERM_RE.lastIndex = 0;

  while ((match = TERM_RE.exec(children)) !== null) {
    if (match.index > lastIndex) {
      parts.push(children.slice(lastIndex, match.index));
    }
    parts.push(<Term key={match.index} term={match[0]} />);
    lastIndex = match.index + match[0].length;
  }
  if (lastIndex < children.length) {
    parts.push(children.slice(lastIndex));
  }

  return (
    <>
      {parts.map((p, i) => (
        <Fragment key={i}>{p}</Fragment>
      ))}
    </>
  );
}
