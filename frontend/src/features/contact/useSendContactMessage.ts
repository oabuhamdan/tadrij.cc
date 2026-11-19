/** Sends a contact message to the team's email (`POST /api/contact`); nothing is cached. */
import { useMutation } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type ContactMessageIn = components["schemas"]["ContactMessageIn"];
export type ContactSubject = ContactMessageIn["subject"];

export const DEFAULT_SUBJECT: ContactSubject = "course_question";

/** The four subjects in the design's order; the first is the default. */
export const CONTACT_SUBJECTS: readonly ContactSubject[] = [
  "course_question",
  "become_trainer",
  "technical",
  "suggestion",
];

export function useSendContactMessage() {
  return useMutation({
    mutationFn: (body: ContactMessageIn) => ok(api.POST("/api/contact", { body })),
  });
}
