import { toApiProfile } from "./profile";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

/**
 * Ask the backend a question, scoped to the user's profile.
 * Returns { answer, sources, num_sources }.
 */
export async function askQuestion(question, profile) {
  const res = await fetch(`${API_BASE}/api/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      profile: profile ? toApiProfile(profile) : null,
    }),
  });

  if (!res.ok) {
    let detail = "";
    try {
      const data = await res.json();
      detail = data?.detail || "";
    } catch {
      /* ignore */
    }
    throw new Error(detail || `Request failed (${res.status})`);
  }

  return res.json();
}

/** Average of relevance scores, as a 0–100 integer. */
export function calcConfidence(sources = []) {
  if (!sources.length) return 0;
  const sum = sources.reduce((acc, s) => acc + (s.relevance_score || 0), 0);
  return Math.round((sum / sources.length) * 100);
}

