/**
 * Creates an account (`POST /api/auth/sign-up`). The answer is the new viewer, so the navbar
 * switches to the signed-in person at once without asking again; every other query is
 * refetched because what it showed was a visitor's view. `onSignedUp` runs first, so the page
 * knows where to go before it sees the signed-in viewer.
 */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";
import { VIEWER_QUERY_KEY } from "../../app/shell";
import type { SignUpValues } from "./signUpRules";

type ViewerOut = components["schemas"]["ViewerOut"];

/** Mutation that creates the account and switches the app to the new viewer. */
export function useSignUp(onSignedUp: () => void) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (values: SignUpValues): Promise<ViewerOut> =>
      ok(
        api.POST("/api/auth/sign-up", {
          body: { display_name: values.name, email: values.email, password: values.password },
        }),
      ),
    onSuccess: async (viewerOut) => {
      onSignedUp();
      queryClient.setQueryData(VIEWER_QUERY_KEY, viewerOut);
      await queryClient.invalidateQueries({ predicate: (query) => query.queryKey[0] !== VIEWER_QUERY_KEY[0] });
    },
  });
}
