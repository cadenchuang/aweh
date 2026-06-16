import { useState, useEffect } from "react";
import { X, Check } from "lucide-react";
import Toggle from "./Toggle";
import { DEGREE_LABELS, saveProfile, universityFromEmail } from "../lib/profile";

const DEGREES = [
  { value: "bachelors", label: "Bachelor's" },
  { value: "masters", label: "Master's" },
  { value: "phd", label: "PhD" },
];

const inputClass =
  "w-full rounded-sm border border-paper-300 bg-paper-50 px-3.5 py-2.5 text-sm text-ink-900 placeholder:text-ink-300 transition-colors focus:border-pine-500 focus:bg-paper-0 focus:outline-none focus:ring-1 focus:ring-pine-500";

function Field({ label, children }) {
  return (
    <div>
      <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-ink-300">
        {label}
      </label>
      {children}
    </div>
  );
}

export default function ProfilePanel({ open, profile, onClose, onSave }) {
  const [draft, setDraft] = useState(profile);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (open) {
      setDraft(profile);
      setSaved(false);
    }
  }, [open, profile]);

  if (!open) return null;

  const set = (patch) => setDraft((d) => ({ ...d, ...patch }));
  const university = universityFromEmail(draft.email) || draft.university;

  const handleSave = () => {
    const result = saveProfile(draft);
    onSave(result);
    setSaved(true);
    setTimeout(() => setSaved(false), 1800);
  };

  return (
    <div className="fixed inset-0 z-40 flex justify-end">
      <div
        className="absolute inset-0 bg-ink-900/30"
        onClick={onClose}
        aria-hidden="true"
      />
      <aside className="relative z-10 flex h-full w-full max-w-md animate-slide-in flex-col rounded-l-lg bg-paper-50 shadow-subtle">
        <header className="flex items-center justify-between border-b border-paper-200 px-6 py-4">
          <h2 className="font-serif text-xl text-ink-900">Your profile</h2>
          <button
            onClick={onClose}
            aria-label="Close"
            className="rounded-sm p-1.5 text-ink-400 transition-colors hover:bg-paper-100 hover:text-ink-700"
          >
            <X size={20} />
          </button>
        </header>

        <div className="flex-1 space-y-5 overflow-y-auto px-6 py-6">
          <Field label="University email">
            <input
              type="email"
              value={draft.email}
              onChange={(e) => set({ email: e.target.value })}
              placeholder="you@university.edu"
              className={inputClass}
            />
          </Field>

          <Field label="University">
            <div className="rounded-sm border border-paper-200 bg-paper-100 px-3.5 py-2.5 text-sm text-ink-500">
              {university || "—"}
              <span className="ml-2 text-xs text-ink-300">(from email)</span>
            </div>
          </Field>

          <Field label="Degree">
            <div className="grid grid-cols-3 gap-2">
              {DEGREES.map((d) => {
                const selected = draft.degree_level === d.value;
                return (
                  <button
                    key={d.value}
                    type="button"
                    onClick={() => set({ degree_level: d.value })}
                    className={`rounded-md border px-2 py-2.5 text-sm font-medium transition-colors ${
                      selected
                        ? "border-pine-500 text-pine-700 ring-1 ring-pine-500"
                        : "border-paper-200 bg-paper-0 text-ink-500 hover:border-paper-400"
                    }`}
                    style={selected ? { backgroundColor: "rgba(30,92,69,0.06)" } : undefined}
                  >
                    {d.label}
                  </button>
                );
              })}
            </div>
          </Field>

          <Field label="Program or major">
            <input
              type="text"
              value={draft.program}
              onChange={(e) => set({ program: e.target.value })}
              placeholder="e.g. Computer Science"
              className={inputClass}
            />
          </Field>

          <Field label="OPT & CPT usage">
            <div className="space-y-2.5">
              <div className="flex items-center justify-between rounded-md border border-paper-200 bg-paper-0 px-3.5 py-3">
                <span className="text-sm text-ink-700">Used OPT before</span>
                <Toggle checked={!!draft.opt_used} onChange={(v) => set({ opt_used: v })} />
              </div>
              <div className="rounded-md border border-paper-200 bg-paper-0 px-3.5 py-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-ink-700">Used CPT before</span>
                  <Toggle
                    checked={!!draft.cpt_used}
                    onChange={(v) =>
                      set({ cpt_used: v, cpt_months_used: v ? draft.cpt_months_used : 0 })
                    }
                  />
                </div>
                {draft.cpt_used && (
                  <div className="mt-3 animate-fade-in border-t border-paper-200 pt-3">
                    <label className="mb-1.5 block text-xs font-medium text-ink-500">
                      How many months?
                    </label>
                    <input
                      type="number"
                      min="0"
                      max="60"
                      value={draft.cpt_months_used}
                      onChange={(e) => set({ cpt_months_used: e.target.value })}
                      className={`w-28 ${inputClass}`}
                    />
                  </div>
                )}
              </div>
            </div>
          </Field>
        </div>

        <footer className="border-t border-paper-200 px-6 py-4">
          <button
            onClick={handleSave}
            className="inline-flex w-full items-center justify-center gap-2 rounded-md bg-pine-500 px-5 py-3 text-sm font-medium text-paper-0 shadow-subtle transition-colors hover:bg-pine-600 active:bg-pine-700"
          >
            {saved ? (
              <>
                <Check size={16} /> Saved
              </>
            ) : (
              "Save changes"
            )}
          </button>
        </footer>
      </aside>
    </div>
  );
}
