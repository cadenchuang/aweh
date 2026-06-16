import { Fragment, isValidElement, cloneElement } from "react";
import { JARGON, JARGON_TERMS } from "../lib/jargon";

function escapeRegExp(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

const CITATION_RE = /\[([^\]]+)\]/g;
const TERM_RE = new RegExp(`\\b(${JARGON_TERMS.map(escapeRegExp).join("|")})\\b`, "g");

/** Inline citation rendered as a monospace pill badge. */
export function CitationPill({ label }) {
  return (
    <span className="mx-0.5 inline-flex items-center whitespace-nowrap rounded-pill border border-paper-300 bg-paper-100 px-2 py-0.5 align-baseline font-mono text-[11px] font-medium text-ink-700">
      {label}
    </span>
  );
}

function JargonInline({ term }) {
  const def = JARGON[term] || JARGON[term.toUpperCase()];
  if (!def) return term;
  return (
    <span className="group relative inline-block">
      <span className="cursor-help border-b border-dotted border-ink-400">{term}</span>
      <span className="pointer-events-none absolute bottom-full left-1/2 z-30 mb-2 hidden w-64 -translate-x-1/2 rounded-md bg-ink-900 px-3 py-2 text-left text-xs font-normal not-italic leading-relaxed text-paper-50 shadow-subtle group-hover:block">
        <span className="mb-0.5 block font-mono text-[11px] font-semibold uppercase tracking-wide text-honey-500">
          {term}
        </span>
        {def}
        <span className="absolute left-1/2 top-full h-2 w-2 -translate-x-1/2 -translate-y-1 rotate-45 bg-ink-900" />
      </span>
    </span>
  );
}

function splitJargon(text, keyBase) {
  const out = [];
  let last = 0;
  let m;
  TERM_RE.lastIndex = 0;
  while ((m = TERM_RE.exec(text)) !== null) {
    if (m.index > last) out.push(text.slice(last, m.index));
    out.push(<JargonInline key={`${keyBase}-j${m.index}`} term={m[0]} />);
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

function processString(text, keyBase) {
  const out = [];
  let last = 0;
  let m;
  CITATION_RE.lastIndex = 0;
  while ((m = CITATION_RE.exec(text)) !== null) {
    if (m.index > last) {
      out.push(...splitJargon(text.slice(last, m.index), `${keyBase}-${last}`));
    }
    out.push(<CitationPill key={`${keyBase}-c${m.index}`} label={m[1]} />);
    last = m.index + m[0].length;
  }
  if (last < text.length) {
    out.push(...splitJargon(text.slice(last), `${keyBase}-${last}`));
  }
  return out;
}

/**
 * Recursively walk React children; transform raw strings into a mix of plain
 * text, citation pills, and jargon tooltips. Leaves elements intact.
 */
export function processChildren(children) {
  const arr = Array.isArray(children) ? children : [children];
  return arr.map((child, i) => {
    if (typeof child === "string") {
      const parts = processString(child, `s${i}`);
      return <Fragment key={i}>{parts}</Fragment>;
    }
    if (isValidElement(child) && child.props && child.props.children) {
      return cloneElement(child, { key: child.key ?? i }, processChildren(child.props.children));
    }
    return <Fragment key={i}>{child}</Fragment>;
  });
}
