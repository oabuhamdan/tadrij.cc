/** The sessions of one calendar month (`GET /api/live/calendar`), asked for with a window wider than the month. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { windowFor } from "./monthGrid";

export function useCalendar(month: string) {
  return useQuery({
    queryKey: ["live", "calendar", month],
    queryFn: () =>
      ok(api.GET("/api/live/calendar", { params: { query: windowFor(month) } })),
  });
}
