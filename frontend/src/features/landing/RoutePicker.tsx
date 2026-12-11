/** "Try your route" (P01): choose a live path and a depth, watch the route drawn, press a stop. A visitor try-out: no request, nothing saved (note `n_depth`). */
import type { UseQueryResult } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { roadmapPath, signUpHref } from "../../app/shell";
import { ButtonLink, DEPTHS, DepthSwitch, ErrorState, LoadingState } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { DestinationPills } from "./DestinationPills";
import styles from "./RoutePicker.module.css";
import { RouteMap } from "./RouteMap";
import { useMainAction } from "./useMainAction";
import { useRoutePicker } from "./useRoutePicker";
import { SHOWN, type PathCardData } from "./useOpenPaths";

export function RoutePicker({ query }: { query: UseQueryResult<PathCardData[]> }) {
  const { t } = useTranslation("landing");
  if (query.isPending) return <LoadingState label={t("picker.loading")} />;
  if (query.isError) {
    return (
      <ErrorState
        title={t("picker.error.title")}
        body={t("picker.error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  if (query.data.length === 0) return null;
  return <Picker destinations={query.data.slice(0, SHOWN)} />;
}

function Picker({ destinations }: { destinations: PathCardData[] }) {
  const { t } = useTranslation("landing");
  const { t: tShared } = useTranslation("design-system");
  const { lang } = useLanguage();
  const { signedIn } = useMainAction();
  const picker = useRoutePicker(destinations);
  const { path, depth } = picker;
  const number = new Intl.NumberFormat(lang, { numberingSystem: "latn" });
  const hours = path.hours?.[depth] ?? 0;
  const steps = path.steps.length;
  const target = signedIn ? `${roadmapPath(path.slug)}?depth=${depth}` : signUpHref({ path: path.slug, depth });

  return (
    <section className={styles.section} aria-labelledby="picker-title">
      <div className={styles.controls}>
        <h2 id="picker-title" className={styles.title}>
          {t("picker.heading")}
        </h2>
        <p className={styles.intro}>{t("picker.intro")}</p>
        <DestinationPills
          label={t("picker.destination")}
          options={destinations.map((item) => ({ slug: item.slug, label: item.title[lang] }))}
          value={path.slug}
          onChange={picker.chooseDestination}
        />
        <div className={styles.depth}>
          <DepthSwitch value={depth} onChange={picker.chooseDepth} label={t("picker.depth")} />
          <ul className={styles.hours}>
            {DEPTHS.map((option) => (
              <li key={option} className={option === depth ? styles.hoursNow : undefined}>
                <span className={styles.srOnly}>{`${tShared(`depth.${option}`)}: `}</span>
                {t("picker.hoursAt", { hours: number.format(path.hours?.[option] ?? 0) })}
              </li>
            ))}
          </ul>
        </div>
        <p role="status" className={styles.summary}>
          {t("picker.summary", {
            steps: t("picker.steps", { count: steps }),
            hours: number.format(hours),
            depth: tShared(`depth.${depth}`),
          })}
        </p>
        <ButtonLink to={target} variant="primary" arrow>
          {t(signedIn ? "picker.open" : "picker.start")}
        </ButtonLink>
      </div>
      <RouteMap
        pathSlug={path.slug}
        nodes={picker.nodes}
        selected={picker.selected}
        depth={depth}
        onSelect={picker.selectNode}
      />
    </section>
  );
}
