import { useState, useRef, useEffect } from "react";
import { Settings, ArrowUp, GraduationCap, Plane, Briefcase, Clock } from "lucide-react";
import { Logo, BookBeacon } from "./Logo";
import { UserMessage, AssistantMessage, ThinkingMessage } from "./Messages";
import ProfilePanel from "./ProfilePanel";
import { askQuestion } from "../lib/api";
import { DEGREE_LABELS } from "../lib/profile";

const SUGGESTIONS = [
  { icon: Briefcase, title: "OPT eligibility", q: "Am I eligible for OPT, and when should I apply?" },
  { icon: GraduationCap, title: "CPT requirements", q: "What are the requirements to qualify for CPT?" },
  { icon: Clock, title: "STEM extension", q: "How does the 24-month STEM OPT extension work?" },
  { icon: Plane, title: "Travel on F-1", q: "What do I need to travel and re-enter the U.S. on F-1 status?" },
];

function Header({ profile, onOpenProfile }) {
  const degree = DEGREE_LABELS[profile?.degree_level] || "";
  return (
    <header className="flex shrink-0 items-center justify-between bg-pine-500 px-5 py-3.5">
      <Logo size={26} variant="pine" />
      <div className="flex items-center gap-4">
        <div className="hidden text-right sm:block">
          <p className="text-sm font-medium text-paper-0">{profile?.university || "Your school"}</p>
          {degree && <p className="text-xs text-ink-300">{degree}</p>}
        </div>
        <button
          onClick={onOpenProfile}
          aria-label="Settings"
          className="rounded-sm p-2 text-paper-100 transition-colors hover:bg-pine-600"
        >
          <Settings size={20} />
        </button>
      </div>
    </header>
  );
}

function EmptyState({ onPick }) {
  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col items-center px-5 py-16 text-center">
      <BookBeacon size={52} />
      <h2 className="mt-6 font-serif text-3xl text-ink-900">What can I help you with?</h2>
      <p className="mt-2 text-sm text-ink-400">
        Ask anything about your F-1 status — every answer is cited.
      </p>
      <div className="mt-10 grid w-full grid-cols-1 gap-3 sm:grid-cols-2">
        {SUGGESTIONS.map((s) => {
          const Icon = s.icon;
          return (
            <button
              key={s.title}
              onClick={() => onPick(s.q)}
              className="group flex items-center gap-3 rounded-md border border-paper-200 bg-paper-0 px-4 py-4 text-left shadow-subtle transition-colors hover:border-pine-500/40"
            >
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-paper-100 text-pine-500 transition-colors group-hover:bg-honey-100">
                <Icon size={18} />
              </span>
              <span className="text-sm font-medium text-ink-900">{s.title}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}

export default function Chat({ profile, onProfileChange }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [panelOpen, setPanelOpen] = useState(false);
  const scrollRef = useRef(null);
  const taRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, loading]);

  const send = async (text) => {
    const q = (text ?? input).trim();
    if (!q || loading) return;

    setInput("");
    setMessages((m) => [...m, { role: "user", text: q }]);
    setLoading(true);

    try {
      const res = await askQuestion(q, profile);
      setMessages((m) => [
        ...m,
        { role: "assistant", answer: res.answer, sources: res.sources || [] },
      ]);
    } catch (err) {
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          error:
            err.message?.includes("Failed to fetch")
              ? "I couldn't reach the server. Make sure the backend is running on localhost:8000."
              : err.message || "Something went wrong. Please try again.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const onTextareaKey = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  const autoGrow = (el) => {
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 160) + "px";
  };

  return (
    <div className="flex h-full flex-col bg-paper-50">
      <Header profile={profile} onOpenProfile={() => setPanelOpen(true)} />

      <div ref={scrollRef} className="flex-1 overflow-y-auto">
        {messages.length === 0 && !loading ? (
          <EmptyState onPick={send} />
        ) : (
          <div className="mx-auto w-full max-w-2xl space-y-8 px-5 py-8">
            {messages.map((m, i) =>
              m.role === "user" ? (
                <UserMessage key={i} text={m.text} />
              ) : (
                <AssistantMessage key={i} message={m} />
              )
            )}
            {loading && <ThinkingMessage />}
          </div>
        )}
      </div>

      <div className="shrink-0 border-t border-paper-200 bg-paper-0 px-5 py-4">
        <div className="mx-auto flex w-full max-w-2xl items-end gap-2.5">
          <textarea
            ref={taRef}
            rows={1}
            value={input}
            onChange={(e) => {
              setInput(e.target.value);
              autoGrow(e.target);
            }}
            onKeyDown={onTextareaKey}
            placeholder="Ask about your F-1 status..."
            className="max-h-40 flex-1 resize-none rounded-sm border border-paper-300 bg-paper-50 px-4 py-3 text-base text-ink-900 placeholder:text-ink-300 transition-colors focus:border-pine-500 focus:bg-paper-0 focus:outline-none focus:ring-1 focus:ring-pine-500"
          />
          <button
            onClick={() => send()}
            disabled={!input.trim() || loading}
            aria-label="Send"
            className="flex h-12 w-12 shrink-0 items-center justify-center rounded-sm bg-pine-500 text-paper-0 shadow-subtle transition-colors hover:bg-pine-600 active:bg-pine-700 disabled:cursor-not-allowed disabled:bg-paper-400"
          >
            <ArrowUp size={20} />
          </button>
        </div>
        <p className="mx-auto mt-2 w-full max-w-2xl text-center text-xs text-ink-300">
          Aweh can make mistakes. Verify important details with your DSO.
        </p>
      </div>

      <ProfilePanel
        open={panelOpen}
        profile={profile}
        onClose={() => setPanelOpen(false)}
        onSave={(p) => {
          onProfileChange(p);
        }}
      />
    </div>
  );
}
