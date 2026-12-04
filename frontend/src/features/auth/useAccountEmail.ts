/** The account-email calls (ADR 0016): verify, resend, forgot and reset. Tokens go only in request bodies. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { VIEWER_QUERY_KEY } from "../../app/shell";

/** Confirms the address behind a mailed token and refreshes the viewer so the notice goes. */
export function useVerifyEmail() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (token: string) => ok(api.POST("/api/auth/verify-email", { body: { token } })),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: VIEWER_QUERY_KEY });
    },
  });
}

/** Mails the signed-in viewer a fresh confirmation link. */
export function useResendVerification() {
  return useMutation({ mutationFn: () => ok(api.POST("/api/auth/resend-verification")) });
}

/** Asks for a reset link; the answer is the same whether or not the address has an account. */
export function useForgotPassword() {
  return useMutation({
    mutationFn: (email: string) => ok(api.POST("/api/auth/forgot-password", { body: { email } })),
  });
}

/** Sets a new password with the mailed token. */
export function useResetPassword() {
  return useMutation({
    mutationFn: (values: { token: string; password: string }) =>
      ok(api.POST("/api/auth/reset-password", { body: values })),
  });
}
