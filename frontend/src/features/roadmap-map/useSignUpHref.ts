/** The sign-up address for this map page: carries its path slug and tried depth, and `?next` back here. */
import { useLocation, useParams } from "react-router";
import { ACCOUNT_PATHS } from "../../app/shell";
import { safeNext } from "../auth/safeNext";
import { parseCarriedRoute } from "../onboarding/carriedRoute";

export function useSignUpHref(): string {
  const location = useLocation();
  const { slug = "" } = useParams();
  const route = parseCarriedRoute(
    new URLSearchParams({
      path: slug,
      depth: new URLSearchParams(location.search).get("depth") ?? "",
    }),
  );
  const params = new URLSearchParams();
  if (route.path) params.set("path", route.path);
  if (route.depth) params.set("depth", route.depth);
  const next = safeNext(`${location.pathname}${location.search}`);
  if (next) params.set("next", next);
  const query = params.toString();
  return query ? `${ACCOUNT_PATHS.signUp}?${query}` : ACCOUNT_PATHS.signUp;
}
