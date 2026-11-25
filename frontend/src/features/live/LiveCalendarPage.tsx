/** The public Our Calendar page (P08): a Saturday-first month grid and the selected day's sessions. */
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { useNow, useTimeZone, useToday } from "../../clock";
import { HOME_PATH, SiteLayout, usePageTitle } from "../../app/shell";
import { Alert, Button } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { CalendarLegend } from "./CalendarLegend";
import { monthTitle } from "./calendarWords";
import { DayPanel } from "./DayPanel";
import styles from "./LiveCalendarPage.module.css";
import { MonthGrid } from "./MonthGrid";
import { MonthHeader } from "./MonthHeader";
import { addMonths, dayKey, daysInMonth, groupByDay, isMonth, monthOf } from "./monthGrid";
import { useCalendar } from "./useCalendar";
import { useLivePaths } from "./useLiveSessions";

/** The day number in `?day=` when it exists in the month. */
function parseDay(value: string | null, month: string): number | undefined {
  const day = Number(value);
  return Number.isInteger(day) && day >= 1 && day <= daysInMonth(month) ? day : undefined;
}

export function LiveCalendarPage() {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  usePageTitle(t("live:calendar.pageTitle"));
  const today = useToday();
  const nowMs = useNow(60_000).getTime();
  const zone = useTimeZone();
  const [params, setParams] = useSearchParams();

  const monthParam = params.get("month");
  const month = isMonth(monthParam) ? monthParam : monthOf(today);
  // Default selection: today inside today's month, else the first of the month.
  const todayInMonth = monthOf(today) === month ? Number(today.slice(8)) : 1;
  const day = parseDay(params.get("day"), month) ?? todayInMonth;

  const calendar = useCalendar(month);
  const pathSlugs = (useLivePaths().data ?? []).map((path) => path.slug);
  const byDay = groupByDay(calendar.data?.items ?? [], zone);
  const selectedKey = dayKey(month, day);

  const go = (next: { month: string; day?: number }) => {
    const query: Record<string, string> = { month: next.month };
    if (next.day !== undefined) query.day = String(next.day);
    setParams(query, { replace: true });
  };

  return (
    <SiteLayout active="calendar" back={{ to: HOME_PATH, label: t("app:back.home") }} crumb={t("live:calendar.crumb")}>
      <div className={styles.page}>
        <div className={styles.intro}>
          <h1 className={styles.title}>{t("live:calendar.heading")}</h1>
          <p className={styles.lead}>{t("live:calendar.intro")}</p>
        </div>
        <div className={styles.layout}>
          <section className={styles.month} aria-busy={calendar.isPending}>
            <MonthHeader
              title={monthTitle(month, lang)}
              onPrevious={() => {
                go({ month: addMonths(month, -1) });
              }}
              onNext={() => {
                go({ month: addMonths(month, 1) });
              }}
            />
            {calendar.isError ? (
              <Alert
                tone="error"
                title={t("live:calendar.error.title")}
                action={
                  <Button
                    variant="secondary"
                    onClick={() => {
                      void calendar.refetch();
                    }}
                  >
                    {t("live:calendar.error.retry")}
                  </Button>
                }
              >
                {t("live:calendar.error.body")}
              </Alert>
            ) : null}
            {calendar.isPending ? <p className={styles.loading}>{t("live:calendar.loading")}</p> : null}
            <MonthGrid
              key={month}
              month={month}
              today={today}
              selectedDay={day}
              byDay={byDay}
              pathSlugs={pathSlugs}
              nowMs={nowMs}
              onPick={(picked) => {
                go({ month, day: picked });
              }}
            />
            <CalendarLegend />
          </section>
          <DayPanel dayKey={selectedKey} today={today} sessions={byDay.get(selectedKey) ?? []} nowMs={nowMs} />
        </div>
      </div>
    </SiteLayout>
  );
}
