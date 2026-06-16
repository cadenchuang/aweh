import { useState } from "react";
import ReactMarkdown from "react-markdown";
import { User, ThumbsUp, ThumbsDown, ExternalLink, BadgeCheck } from "lucide-react";
import { BookBeaconAvatar } from "./Logo";
import { processChildren, CitationPill } from "./RichText";
import { WarningCallout, DangerCallout, parseAnswer } from "./Callouts";
import { calcConfidence } from "../lib/api";

const md = (Tag) => {
  const C = ({ children }) => <Tag>{processChildren(children)}</Tag>;
  C.displayName = `md(${Tag})`;
  return C;
};

const markdownComponents = {
  p: md("p"),
  li: md("li"),
  strong: md("strong"),
  em: md("em"),
  h1: md("h1"),
  h2: md("h2"),
  h3: md("h3"),
  td: md("td"),
  th: md("th"),
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noreferrer noopener">
      {children}
    </a>
  ),
};

function confidenceLabel(pct) {
  if (pct >= 85) return "Well grounded";
  if (pct >= 70) return "Grounded";
  if (pct >= 50) return "Partially grounded";
  return "Limited grounding";
}

function hostFromUrl(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return null;
  }
}

function ConfidenceIndicator({ pct }) {
  return (
    <div className="mt-5 flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-paper-200 pt-4">
      <div className="flex items-center gap-2.5">
        <span className="text-sm font-medium text-ink-700">{confidenceLabel(pct)}</span>
        <span className="h-1.5 w-28 overflow-hidden rounded-pill bg-paper-200">
          <span
            className="block h-full rounded-pill bg-pine-500 transition-all"
            style={{ width: `${pct}%` }}
          />
        </span>
        <span className="font-mono text-xs text-ink-400">{pct}%</span>
      </div>
      <span className="inline-flex items-center gap-1.5 rounded-pill border border-pine-500/25 bg-honey-100/0 px-2.5 py-0.5 text-xs font-medium text-pine-500"
            style={{ backgroundColor: "rgba(30,92,69,0.06)" }}>
        <BadgeCheck size={13} />
        Fully cited
      </span>
    </div>
  );
}

function SourceCard({ index, source }) {
  const pct = Math.round((source.relevance_score || 0) * 100);
  const host = hostFromUrl(source.source_url);
  const Wrapper = source.source_url ? "a" : "div";
  const wrapperProps = source.source_url
    ? { href: source.source_url, target: "_blank", rel: "noreferrer noopener" }
    : {};

  return (
    <Wrapper
      {...wrapperProps}
      className={`group flex items-start gap-3 rounded-md border border-paper-200 bg-paper-0 px-3.5 py-3 transition-colors ${
        source.source_url ? "hover:border-paper-400" : ""
      }`}
    >
      <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-pill bg-pine-500 text-xs font-semibold text-paper-0">
        {index}
      </span>
      <div className="min-w-0 flex-1">
        <div className="flex items-start justify-between gap-2">
          <p className="text-sm font-medium leading-snug text-ink-900">{source.source_name}</p>
          {source.source_url && (
            <ExternalLink size={14} className="mt-0.5 shrink-0 text-ink-300 group-hover:text-pine-500" />
          )}
        </div>
        <div className="mt-1.5 flex items-center gap-2 text-xs text-ink-400">
          {source.page_number != null && <span className="font-mono">P.{source.page_number}</span>}
          {host && <span className="truncate">{host}</span>}
        </div>
        <div className="mt-2 flex items-center gap-2">
          <span className="h-1 w-24 overflow-hidden rounded-pill bg-paper-200">
            <span className="block h-full rounded-pill bg-pine-500" style={{ width: `${pct}%` }} />
          </span>
          <span className="font-mono text-[11px] text-ink-400">{pct}% match</span>
        </div>
      </div>
    </Wrapper>
  );
}

function Feedback() {
  const [vote, setVote] = useState(null);
  return (
    <div className="mt-2.5 flex items-center gap-1 pl-11">
      <button
        onClick={() => setVote(vote === "up" ? null : "up")}
        aria-label="Helpful"
        className={`rounded-sm p-1.5 transition-colors hover:bg-paper-100 ${
          vote === "up" ? "text-pine-500" : "text-ink-300"
        }`}
      >
        <ThumbsUp size={15} />
      </button>
      <button
        onClick={() => setVote(vote === "down" ? null : "down")}
        aria-label="Not helpful"
        className={`rounded-sm p-1.5 transition-colors hover:bg-paper-100 ${
          vote === "down" ? "text-feedback-danger" : "text-ink-300"
        }`}
      >
        <ThumbsDown size={15} />
      </button>
    </div>
  );
}

export function UserMessage({ text }) {
  return (
    <div className="animate-fade-in">
      <div className="mb-2 flex items-center gap-2.5">
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-pill bg-paper-300">
          <User size={15} className="text-ink-700" />
        </span>
        <span className="text-sm font-medium text-ink-500">You</span>
      </div>
      <p className="pl-[38px] text-base leading-relaxed text-ink-900">{text}</p>
    </div>
  );
}

export function AssistantMessage({ message }) {
  const { answer, sources = [], error } = message;
  const { warning, danger, body } = parseAnswer(answer || "");
  const pct = calcConfidence(sources);

  return (
    <div className="animate-fade-in">
      <div className="mb-2 flex items-center gap-2.5">
        <BookBeaconAvatar size={28} />
        <span className="text-sm font-medium text-ink-500">Aweh</span>
      </div>

      <div className="pl-[38px]">
        {error ? (
          <div className="rounded-md border border-paper-200 bg-paper-0 px-4 py-3.5 text-sm text-feedback-danger">
            {error}
          </div>
        ) : (
          <div className="rounded-md border border-paper-200 bg-paper-0 p-5 shadow-subtle">
            {warning && (
              <div className="mb-4">
                <WarningCallout>
                  <ReactMarkdown components={markdownComponents}>{warning}</ReactMarkdown>
                </WarningCallout>
              </div>
            )}
            {danger && (
              <div className="mb-4">
                <DangerCallout explanation={danger.explanation} steps={danger.steps} />
              </div>
            )}

            {body && (
              <div className="answer-prose">
                <ReactMarkdown components={markdownComponents}>{body}</ReactMarkdown>
              </div>
            )}

            {sources.length > 0 && <ConfidenceIndicator pct={pct} />}

            {sources.length > 0 && (
              <div className="mt-5">
                <p className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-ink-300">
                  Sources
                </p>
                <div className="space-y-2.5">
                  {sources.map((s, i) => (
                    <SourceCard key={i} index={i + 1} source={s} />
                  ))}
                </div>
              </div>
            )}

            <p className="mt-5 border-t border-paper-200 pt-4 text-xs italic leading-relaxed text-ink-400">
              Aweh provides general information grounded in official sources, not legal advice.
              For decisions about your status, confirm with your DSO or an immigration attorney.
            </p>
          </div>
        )}
      </div>

      {!error && <Feedback />}
    </div>
  );
}

export function ThinkingMessage() {
  return (
    <div className="animate-fade-in">
      <div className="mb-2 flex items-center gap-2.5">
        <BookBeaconAvatar size={28} />
        <span className="text-sm font-medium text-ink-500">Aweh</span>
      </div>
      <div className="flex items-center gap-3 pl-[38px]">
        <span className="flex items-center gap-1">
          {[0, 1, 2].map((i) => (
            <span
              key={i}
              className="h-1.5 w-1.5 rounded-pill bg-pine-500 animate-dot-bounce"
              style={{ animationDelay: `${i * 0.16}s` }}
            />
          ))}
        </span>
        <span className="text-sm text-ink-400">Searching official sources...</span>
      </div>
    </div>
  );
}
