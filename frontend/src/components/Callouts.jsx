import { HelpCircle, AlertTriangle } from "lucide-react";

/**
 * Remove emoji/pictographs from model-generated text so the interface stays
 * emoji-free (icons come from lucide-react instead). Collapses the whitespace
 * left behind, e.g. "## ✅ Eligible" -> "## Eligible".
 */
export function stripEmoji(text = "") {
  return text
    .replace(
      /[\u{1F000}-\u{1FAFF}\u{2600}-\u{27BF}\u{2300}-\u{23FF}\u{2B00}-\u{2BFF}\u{FE00}-\u{FE0F}\u{1F1E6}-\u{1F1FF}\u{200D}]/gu,
      ""
    )
    .replace(/[ \t]{2,}/g, " ")
    .replace(/^([#>\-*\d.]+)\s+(?=\s|$)/gm, "$1 ")
    .replace(/[ \t]+$/gm, "");
}

/**
 * Warm clarifying callout — shown when Aweh needs more information before
 * giving a confident answer.
 */
export function WarningCallout({ title = "Before I answer", children }) {
  return (
    <div
      className="rounded-md border-l-4 border-honey-500 px-4 py-3.5"
      style={{ backgroundColor: "#FBEFD9" }}
    >
      <div className="flex items-start gap-3">
        <HelpCircle size={18} className="mt-0.5 shrink-0 text-honey-500" />
        <div className="min-w-0">
          <h4 className="font-serif text-base text-ink-900">{title}</h4>
          <div className="mt-1 text-sm leading-relaxed text-ink-700">{children}</div>
        </div>
      </div>
    </div>
  );
}

/**
 * Serious-situation callout — explains why a situation is high-stakes, then
 * lists concrete next steps in a pine-tinted card.
 */
export function DangerCallout({ title = "This needs prompt attention", explanation, steps = [] }) {
  return (
    <div
      className="rounded-md px-4 py-3.5"
      style={{ backgroundColor: "#FEF3E7", border: "1px solid #F0D4AD" }}
    >
      <div className="flex items-start gap-3">
        <AlertTriangle size={18} className="mt-0.5 shrink-0" style={{ color: "#92400E" }} />
        <div className="min-w-0 flex-1">
          <h4 className="font-serif text-base" style={{ color: "#92400E" }}>
            {title}
          </h4>
          {explanation && (
            <p className="mt-1 text-sm leading-relaxed" style={{ color: "#92400E" }}>
              {explanation}
            </p>
          )}
          {steps.length > 0 && (
            <div
              className="mt-3 rounded-sm px-3.5 py-3"
              style={{ backgroundColor: "rgba(30,92,69,0.06)", border: "1px solid rgba(30,92,69,0.18)" }}
            >
              <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-pine-700">
                Next steps
              </p>
              <ol className="space-y-2">
                {steps.map((s, i) => (
                  <li key={i} className="flex gap-2.5 text-sm leading-relaxed text-ink-900">
                    <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-pill bg-pine-500 text-[11px] font-semibold text-paper-0">
                      {i + 1}
                    </span>
                    <span>{s}</span>
                  </li>
                ))}
              </ol>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

/**
 * Parse an answer for optional callout blocks.
 * Supports explicit fenced syntax the backend/model can emit:
 *   :::warning
 *   ...text...
 *   :::
 *   :::danger
 *   Explanation text.
 *   1. First step
 *   2. Second step
 *   :::
 * Returns { warning, danger, body } where body is the markdown with the
 * callout blocks removed.
 */
export function parseAnswer(answer = "") {
  let body = stripEmoji(answer);
  let warning = null;
  let danger = null;

  const warnMatch = body.match(/:::warning\s*([\s\S]*?):::/i);
  if (warnMatch) {
    warning = warnMatch[1].trim();
    body = body.replace(warnMatch[0], "").trim();
  }

  const dangerMatch = body.match(/:::danger\s*([\s\S]*?):::/i);
  if (dangerMatch) {
    const raw = dangerMatch[1].trim();
    const lines = raw.split("\n").map((l) => l.trim()).filter(Boolean);
    const steps = [];
    const explanationLines = [];
    for (const line of lines) {
      const m = line.match(/^(?:\d+[.)]|[-*])\s+(.*)$/);
      if (m) steps.push(m[1]);
      else explanationLines.push(line);
    }
    danger = { explanation: explanationLines.join(" "), steps };
    body = body.replace(dangerMatch[0], "").trim();
  }

  return { warning, danger, body };
}
