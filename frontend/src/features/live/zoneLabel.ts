/** The display zone as people say it: "Amman time" / "توقيت عمّان", else the zone's city. */
import { useTranslation } from "react-i18next";
import { useTimeZone } from "../../clock";

export function useZoneLabel(): string {
  const { t } = useTranslation();
  const zone = useTimeZone();
  if (zone === "Asia/Amman") return t("live:zone.amman");
  const city = (zone.split("/").pop() ?? zone).replaceAll("_", " ");
  return t("live:zone.other", { city });
}
