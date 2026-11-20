/** The sign-up address that brings the visitor back to this very map page (`?next`). */
import { useLocation } from "react-router";
import { ACCOUNT_PATHS } from "../../app/shell";
import { withNext } from "../auth/safeNext";

export function useSignUpHref(): string {
  const location = useLocation();
  return withNext(
    ACCOUNT_PATHS.signUp,
    `${location.pathname}${location.search}`,
  );
}
