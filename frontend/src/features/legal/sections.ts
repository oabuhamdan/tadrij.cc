/** The sections of each legal document, in reading order; their copy is in `strings.{en,ar}.json`. */

export type LegalDocumentName = "privacy" | "terms";

export const LEGAL_SECTIONS: Record<LegalDocumentName, readonly string[]> = {
  privacy: [
    "operator",
    "collected",
    "notCollected",
    "analytics",
    "cookies",
    "thirdParty",
    "progressCard",
    "retention",
    "rights",
    "children",
    "changes",
    "contact",
  ],
  terms: [
    "operator",
    "accounts",
    "use",
    "contributions",
    "thirdParty",
    "availability",
    "termination",
    "changes",
    "law",
  ],
};
