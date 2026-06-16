import { BookBeacon } from "./Logo";

export default function Welcome({ onGetStarted }) {
  return (
    <div className="flex min-h-full items-center justify-center bg-paper-50 px-6 py-16">
      <div className="flex w-full max-w-md flex-col items-center text-center animate-fade-in">
        <BookBeacon size={72} />

        <h1 className="wordmark mt-6 text-5xl lowercase text-pine-500">aweh</h1>

        <p className="mt-6 max-w-sm font-serif text-xl leading-relaxed text-ink-700">
          Clear answers to your F-1 visa questions, grounded in official guidance.
        </p>

        <button
          onClick={onGetStarted}
          className="mt-10 rounded-md bg-pine-500 px-8 py-3 text-base font-medium text-paper-0 shadow-subtle transition-colors hover:bg-pine-600 active:bg-pine-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-pine-500 focus-visible:ring-offset-2 focus-visible:ring-offset-paper-50"
        >
          Get started
        </button>

        <p className="mt-5 text-sm text-ink-400">
          Every answer is cited from USCIS and ICE sources.
        </p>
      </div>
    </div>
  );
}
