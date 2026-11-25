/** "Useful N": a toggle for a signed-in student, a sign-in link for a visitor, disabled on the viewer's own contribution. */
import { Link } from "react-router";
import { useTranslation } from "react-i18next";
import type { CommunityContributionData } from "./types";
import styles from "./UsefulButton.module.css";
import { useAccountHref } from "./useAccountHref";

interface UsefulButtonProps {
  contribution: CommunityContributionData;
  signedIn: boolean;
  onToggle: (on: boolean) => void;
}

export function UsefulButton({ contribution, signedIn, onToggle }: UsefulButtonProps) {
  const { t } = useTranslation("contributions");
  const signInHref = useAccountHref("signIn");
  const label = `${t("useful.label")} ${String(contribution.useful_count)}`;

  if (!signedIn) {
    return (
      <Link to={signInHref} className={styles.vote}>
        {label}
      </Link>
    );
  }
  return (
    <button
      type="button"
      className={styles.vote}
      aria-pressed={contribution.voted}
      disabled={contribution.mine}
      title={contribution.mine ? t("useful.ownTitle") : undefined}
      onClick={() => {
        onToggle(!contribution.voted);
      }}
    >
      {label}
    </button>
  );
}
