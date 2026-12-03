/** The gate itself, loaded with the page it guards (see `gatedRoute`). */
import type { ReactNode } from "react";
import { NotFoundPage } from "../../app/NotFoundPage";
import { useViewer } from "../../app/shell";
import { LoadingState } from "../../design-system";
import { type SectionKey, useSiteSections } from "./useSiteSections";

/** Children for a visible section or an admin; not-found for everyone else; a skeleton while either is unknown. */
export function SectionGate({ section, children }: { section: SectionKey; children: ReactNode }) {
  const sections = useSiteSections();
  const { status, viewer } = useViewer();
  if (!sections.ready || status === "loading") return <LoadingState />;
  if (sections.isVisible(section) || viewer?.panels.includes("admin") === true) return <>{children}</>;
  return <NotFoundPage />;
}
