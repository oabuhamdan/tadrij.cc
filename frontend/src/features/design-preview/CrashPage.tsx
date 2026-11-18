import { useTranslation } from "react-i18next";

/** Throws while rendering, so journeys can see the router's error page (`/design-system/crash`). */
export function CrashPage(): never {
  const { t } = useTranslation();
  throw new Error(t("design-preview:crash.message"));
}
