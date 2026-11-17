/** The app's one TanStack Query client: 4xx answers are final (no retry), others retry once. */
import { QueryClient } from "@tanstack/react-query";
import { ApiError } from "./ApiError";

function shouldRetry(failureCount: number, error: unknown): boolean {
  const clientError = error instanceof ApiError && error.status >= 400 && error.status < 500;
  return !clientError && failureCount < 1;
}

export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: shouldRetry, refetchOnWindowFocus: false },
      mutations: { retry: false },
    },
  });
}
