const STORAGE_KEY = "aweh.profile.v1";

export const DEGREE_LABELS = {
  bachelors: "Bachelor's",
  masters: "Master's",
  phd: "PhD",
};

export const emptyProfile = {
  email: "",
  university: "",
  degree_level: "",
  program: "",
  opt_used: false,
  cpt_used: false,
  cpt_months_used: 0,
};

/**
 * Derive a readable university name from an email domain.
 * stanford.edu -> "Stanford", mit.edu -> "Mit", cs.berkeley.edu -> "Berkeley".
 * Best-effort: strips common subdomains and the TLD, title-cases the result.
 */
export function universityFromEmail(email) {
  if (!email || !email.includes("@")) return "";
  const domain = email.split("@")[1]?.toLowerCase().trim();
  if (!domain) return "";

  const parts = domain.split(".").filter(Boolean);
  // drop the TLD (edu/com/...) and any leading common subdomains
  const trimmed = parts.filter(
    (p) => !["edu", "com", "org", "net", "ac", "uk", "ca", "au", "in"].includes(p)
  );
  const common = new Set([
    "mail", "email", "alumni", "my", "g", "go", "cs", "eng", "grad", "students", "student",
  ]);
  const meaningful = trimmed.filter((p) => !common.has(p));
  const core = (meaningful.length ? meaningful : trimmed)[
    (meaningful.length ? meaningful : trimmed).length - 1
  ];
  if (!core) return "";
  return core
    .split("-")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export function loadProfile() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    return { ...emptyProfile, ...JSON.parse(raw) };
  } catch {
    return null;
  }
}

export function saveProfile(profile) {
  try {
    const toSave = { ...profile, university: universityFromEmail(profile.email) || profile.university };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(toSave));
    return toSave;
  } catch {
    return profile;
  }
}

export function clearProfile() {
  try {
    localStorage.removeItem(STORAGE_KEY);
  } catch {
    /* ignore */
  }
}

/** Shape the profile into the payload the API expects. */
export function toApiProfile(profile) {
  return {
    university: universityFromEmail(profile.email) || profile.university || null,
    degree_level: profile.degree_level || null,
    program: profile.program || null,
    opt_used: !!profile.opt_used,
    cpt_months_used: profile.cpt_used ? Number(profile.cpt_months_used) || 0 : 0,
  };
}
