/** Home's main button (hero and closing call to action): "Start your path for free", or "Open my panel" when signed in. */
import { useTranslation } from "react-i18next";
import { ButtonLink } from "../../design-system";
import { useMainAction } from "./useMainAction";

export function MainActionButton({ variant }: { variant: "primary" | "accent" }) {
  const { t } = useTranslation("landing");
  const action = useMainAction();
  return (
    <ButtonLink to={action.to} variant={variant} arrow>
      {t(action.labelKey)}
    </ButtonLink>
  );
}
