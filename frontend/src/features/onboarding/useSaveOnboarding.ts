/** Saves the answers (`PUT /api/onboarding`) and returns the suggestion; idempotent, so retry is safe. */
import { useMutation } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type OnboardingForm = components["schemas"]["OnboardingForm"];
export type OnboardingResult = components["schemas"]["OnboardingResult"];

export function useSaveOnboarding() {
  return useMutation({
    mutationFn: (form: OnboardingForm): Promise<OnboardingResult> =>
      ok(api.PUT("/api/onboarding", { body: form })),
  });
}
