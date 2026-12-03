/** A route whose page exists only while its section is shown: hidden gives visitors the not-found page and mounts nothing (ADR 0015). */
import type { ComponentType } from "react";
import type { RouteObject } from "react-router";
import type { SectionKey } from "./sectionKey";

/** A lazy route at `path` whose page is loaded by `load` and wrapped in `SectionGate`. */
export function gatedRoute(path: string, section: SectionKey, load: () => Promise<ComponentType>): RouteObject {
  return {
    path,
    lazy: async () => {
      const [Page, { SectionGate }] = await Promise.all([load(), import("./SectionGate")]);
      return {
        Component: () => (
          <SectionGate section={section}>
            <Page />
          </SectionGate>
        ),
      };
    },
  };
}
