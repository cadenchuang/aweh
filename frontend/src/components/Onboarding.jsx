import { useState } from "react";
import { ArrowLeft, ArrowRight, GraduationCap, Check } from "lucide-react";
import { BookBeacon } from "./Logo";
import Toggle from "./Toggle";
import { emptyProfile, saveProfile } from "../lib/profile";

const DEGREES = [
  { value: "bachelors", label: "Bachelor's" },
  { value: "masters", label: "Master's" },
  { value: "phd", label: "PhD" },
];

const TOTAL_STEPS = 4;

function ProgressBar({ step }) {
  return (
    <div className="flex w-full max-w-md items-center gap-2">
      {Array.from({ length: TOTAL_STEPS }).map((_, i) => (
        <span
          key={i}
          className={`h-1 flex-1 rounded-pill transition-colors duration-300 ${
            i < step ? "bg-pine-500" : "bg-paper-300"
          }`}
        />
      ))}
    </div>
  );
}

function Helper({ children }) {
  return <p className="mt-3 text-sm leading-relaxed text-ink-400">{children}</p>;
}

function QuestionHeading({ children }) {
  return <h2 className="font-serif text-2xl leading-snug text-ink-900">{children}</h2>;
}

const inputClass =
  "w-full rounded-sm border border-paper-300 bg-paper-50 px-4 py-3 text-base text-ink-900 placeholder:text-ink-300 transition-colors focus:border-pine-500 focus:bg-paper-0 focus:outline-none focus:ring-1 focus:ring-pine-500";

export default function Onboarding({ initial, onComplete }) {
  const [step, setStep] = useState(1);
  const [data, setData] = useState({ ...emptyProfile, ...(initial || {}) });

  const set = (patch) => setData((d) => ({ ...d, ...patch }));

  const canContinue = () => {
    if (step === 1) return data.email.includes("@") && data.email.includes(".");
    if (step === 2) return !!data.degree_level;
    if (step === 3) return data.program.trim().length > 0;
    return true;
  };

  const next = () => {
    if (step < TOTAL_STEPS) {
      setStep((s) => s + 1);
    } else {
      const saved = saveProfile(data);
      onComplete(saved);
    }
  };

  const back = () => setStep((s) => Math.max(1, s - 1));

  return (
    <div className="flex min-h-full flex-col items-center bg-paper-50 px-6 py-10">
      <div className="flex w-full max-w-md flex-col items-center">
        <BookBeacon size={36} />
        <div className="mt-8 w-full">
          <ProgressBar step={step} />
          <p className="mt-2 text-xs font-medium uppercase tracking-wide text-ink-300">
            Step {step} of {TOTAL_STEPS}
          </p>
        </div>
      </div>

      <div className="mt-10 w-full max-w-md flex-1" key={step}>
        <div className="animate-fade-in">
          {step === 1 && (
            <div>
              <QuestionHeading>What's your university email?</QuestionHeading>
              <input
                autoFocus
                type="email"
                inputMode="email"
                value={data.email}
                onChange={(e) => set({ email: e.target.value })}
                onKeyDown={(e) => e.key === "Enter" && canContinue() && next()}
                placeholder="you@university.edu"
                className={`mt-6 ${inputClass}`}
              />
              <Helper>
                We use this to identify your school. Your email stays on your device.
              </Helper>
            </div>
          )}

          {step === 2 && (
            <div>
              <QuestionHeading>What degree are you pursuing?</QuestionHeading>
              <div className="mt-6 space-y-3">
                {DEGREES.map((d) => {
                  const selected = data.degree_level === d.value;
                  return (
                    <button
                      key={d.value}
                      type="button"
                      onClick={() => set({ degree_level: d.value })}
                      className={`flex w-full items-center gap-3 rounded-md border px-4 py-4 text-left transition-colors ${
                        selected
                          ? "border-pine-500 bg-honey-100/40 ring-1 ring-pine-500"
                          : "border-paper-200 bg-paper-0 hover:border-paper-400"
                      }`}
                      style={selected ? { backgroundColor: "rgba(30,92,69,0.06)" } : undefined}
                    >
                      <GraduationCap
                        size={20}
                        className={selected ? "text-pine-500" : "text-ink-400"}
                      />
                      <span
                        className={`flex-1 text-base font-medium ${
                          selected ? "text-pine-700" : "text-ink-700"
                        }`}
                      >
                        {d.label}
                      </span>
                      {selected && <Check size={18} className="text-pine-500" />}
                    </button>
                  );
                })}
              </div>
              <Helper>This determines your OPT and STEM eligibility.</Helper>
            </div>
          )}

          {step === 3 && (
            <div>
              <QuestionHeading>What's your program or major?</QuestionHeading>
              <input
                autoFocus
                type="text"
                value={data.program}
                onChange={(e) => set({ program: e.target.value })}
                onKeyDown={(e) => e.key === "Enter" && canContinue() && next()}
                placeholder="e.g. Computer Science"
                className={`mt-6 ${inputClass}`}
              />
              <Helper>
                STEM-designated programs qualify for extended work authorization.
              </Helper>
            </div>
          )}

          {step === 4 && (
            <div>
              <QuestionHeading>Have you used OPT or CPT before?</QuestionHeading>
              <div className="mt-6 space-y-3">
                <div className="flex items-center justify-between rounded-md border border-paper-200 bg-paper-0 px-4 py-4">
                  <span className="text-base text-ink-700">I have used OPT before</span>
                  <Toggle
                    checked={!!data.opt_used}
                    onChange={(v) => set({ opt_used: v })}
                  />
                </div>

                <div className="rounded-md border border-paper-200 bg-paper-0 px-4 py-4">
                  <div className="flex items-center justify-between">
                    <span className="text-base text-ink-700">I have used CPT before</span>
                    <Toggle
                      checked={!!data.cpt_used}
                      onChange={(v) =>
                        set({ cpt_used: v, cpt_months_used: v ? data.cpt_months_used : 0 })
                      }
                    />
                  </div>
                  {data.cpt_used && (
                    <div className="mt-4 animate-fade-in border-t border-paper-200 pt-4">
                      <label className="block text-sm font-medium text-ink-500">
                        How many months?
                      </label>
                      <input
                        type="number"
                        min="0"
                        max="60"
                        value={data.cpt_months_used}
                        onChange={(e) => set({ cpt_months_used: e.target.value })}
                        placeholder="0"
                        className={`mt-2 w-32 ${inputClass}`}
                      />
                    </div>
                  )}
                </div>
              </div>
              <Helper>CPT usage can affect your OPT eligibility.</Helper>
            </div>
          )}
        </div>
      </div>

      <div className="flex w-full max-w-md items-center justify-between pt-10">
        <button
          type="button"
          onClick={back}
          disabled={step === 1}
          className="inline-flex items-center gap-1.5 rounded-md px-4 py-2.5 text-sm font-medium text-ink-500 transition-colors hover:bg-paper-100 disabled:cursor-not-allowed disabled:opacity-0"
        >
          <ArrowLeft size={16} />
          Back
        </button>

        <button
          type="button"
          onClick={next}
          disabled={!canContinue()}
          className="inline-flex items-center gap-1.5 rounded-md bg-pine-500 px-6 py-2.5 text-sm font-medium text-paper-0 shadow-subtle transition-colors hover:bg-pine-600 active:bg-pine-700 disabled:cursor-not-allowed disabled:bg-paper-400 disabled:text-paper-100 disabled:shadow-none"
        >
          {step === TOTAL_STEPS ? "Finish" : "Continue"}
          <ArrowRight size={16} />
        </button>
      </div>
    </div>
  );
}
