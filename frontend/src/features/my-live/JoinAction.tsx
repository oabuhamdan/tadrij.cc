/**
 * The Join action of a registered session: a disabled "Join · opens 6:20 PM" before the window,
 * the primary https link while it is open. Refetches the list once when the clock crosses
 * `join_opens_at`, because only then does the server hand out the link.
 */
import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { useNow, useTimeZone, formatTime } from "../../clock";
import { toDate } from "../../clock/clockSource";
import { httpsUrlOrNull } from "../../design-system/media";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./JoinAction.module.css";
import { joinLinkDue, joinStateAt } from "./joinState";
import { MY_LIVE_KEY, type MyLiveSessionData } from "./useMyLive";

export function JoinAction({ session }: { session: MyLiveSessionData }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const now = useNow().getTime();
  const opens = Date.parse(session.join_opens_at);
  const state = joinStateAt(opens, Date.parse(session.ends_at), now);
  const joinUrl = httpsUrlOrNull(session.join_url);
  const queryClient = useQueryClient();
  const asked = useRef(false);
  const due = joinLinkDue(state, joinUrl);

  useEffect(() => {
    if (!due || asked.current) return;
    asked.current = true;
    void queryClient.invalidateQueries({ queryKey: [MY_LIVE_KEY] });
  }, [due, queryClient]);

  if (state === "over") return null;
  if (state === "open" && joinUrl) {
    return (
      <a
        className={styles.join}
        href={joinUrl}
        target="_blank"
        rel="noopener noreferrer"
      >
        {t("my-live:join")}
        <span className="visually-hidden"> {t("live:session.newTab")}</span>
      </a>
    );
  }
  return (
    <button type="button" aria-disabled="true" className={styles.waiting}>
      {t("my-live:joinOpens", { time: formatTime(toDate(opens), lang, zone) })}
    </button>
  );
}
