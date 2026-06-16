/**
 * Immigration jargon glossary. Terms found in assistant answers get a dotted
 * underline and a tooltip with a plain-language definition.
 * Keys are matched case-insensitively as whole words.
 */
export const JARGON = {
  DSO: "Designated School Official — the staff member at your university authorized to advise F-1 students and update your SEVIS record.",
  OPT: "Optional Practical Training — temporary employment authorization for up to 12 months that lets F-1 students work in their field of study.",
  CPT: "Curricular Practical Training — work authorization tied to your academic program, such as a required internship, granted before you graduate.",
  EAD: "Employment Authorization Document — the physical card from USCIS that proves you're allowed to work, required before starting OPT.",
  SEVIS: "Student and Exchange Visitor Information System — the federal database that tracks F-1 students and their status.",
  "I-20": "Form I-20 — the Certificate of Eligibility issued by your school that proves you're enrolled and maintaining F-1 status.",
  "I-765": "Form I-765 — the application for an Employment Authorization Document (EAD), filed to request OPT.",
  STEM: "Science, Technology, Engineering, and Mathematics — degrees on the federal STEM list qualify for a 24-month OPT extension.",
  USCIS: "U.S. Citizenship and Immigration Services — the agency that adjudicates work authorization and immigration benefits.",
  ICE: "U.S. Immigration and Customs Enforcement — the agency that oversees SEVP and the F-1 student program.",
  SEVP: "Student and Exchange Visitor Program — the ICE program that manages schools and F-1/M-1 students.",
  "F-1": "F-1 — the nonimmigrant visa status for full-time academic students in the United States.",
};

// Longest-first so multi-character/compound terms match before substrings.
export const JARGON_TERMS = Object.keys(JARGON).sort((a, b) => b.length - a.length);
