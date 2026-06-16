/** A composed yes/no switch — pine when on, paper when off. */
export default function Toggle({ checked, onChange, labelOn = "Yes", labelOff = "No" }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className="inline-flex items-center gap-2.5 focus:outline-none"
    >
      <span
        className={`relative inline-flex h-6 w-11 shrink-0 items-center rounded-pill border transition-colors ${
          checked
            ? "border-pine-500 bg-pine-500"
            : "border-paper-400 bg-paper-200"
        }`}
      >
        <span
          className={`inline-block h-4 w-4 transform rounded-pill bg-paper-0 shadow-subtle transition-transform ${
            checked ? "translate-x-6" : "translate-x-1"
          }`}
        />
      </span>
      <span className={`text-sm font-medium ${checked ? "text-pine-500" : "text-ink-400"}`}>
        {checked ? labelOn : labelOff}
      </span>
    </button>
  );
}
