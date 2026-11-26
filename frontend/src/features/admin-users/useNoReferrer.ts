import { useEffect } from "react";

/** Asks the browser to send no referrer from this page while it is mounted (the token is in the address). */
export function useNoReferrer(): void {
  useEffect(() => {
    const meta = document.createElement("meta");
    meta.name = "referrer";
    meta.content = "no-referrer";
    document.head.appendChild(meta);
    return () => {
      meta.remove();
    };
  }, []);
}
