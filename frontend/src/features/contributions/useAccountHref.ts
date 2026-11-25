/** Sign-in or sign-up address that brings the person back to this very page (`?next`). */
import { useLocation } from "react-router";
import { ACCOUNT_PATHS } from "../../app/shell";
import { withNext } from "../auth/safeNext";

export function useAccountHref(page: keyof typeof ACCOUNT_PATHS): string {
  const location = useLocation();
  return withNext(ACCOUNT_PATHS[page], `${location.pathname}${location.search}`);
}
