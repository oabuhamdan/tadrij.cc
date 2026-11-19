/**
 * Creates an account (`POST /api/auth/sign-up`) and switches the app to the new viewer.
 * `onSignedUp` runs first, so the page knows where to go before it sees the signed-in viewer.
 */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { SignUpValues } from "./signUpRules";
import { switchToViewer, type ViewerOut } from "./switchViewer";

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
      await switchToViewer(queryClient, viewerOut);
    },
  });
}
