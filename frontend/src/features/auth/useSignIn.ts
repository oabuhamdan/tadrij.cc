/**
 * Signs in (`POST /api/auth/sign-in`) and switches the app to that viewer. Where to go next is
 * the page's signed-in redirect (a safe `?next`, else the dashboard).
 */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { switchToViewer, type ViewerOut } from "./switchViewer";

export interface SignInValues {
  email: string;
  password: string;
}

/** Mutation that checks the email and password and switches the app to the signed-in viewer. */
export function useSignIn() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (values: SignInValues): Promise<ViewerOut> => ok(api.POST("/api/auth/sign-in", { body: values })),
    onSuccess: async (viewerOut) => {
      await switchToViewer(queryClient, viewerOut);
    },
  });
}
