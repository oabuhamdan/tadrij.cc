/**
 * A small "Report" link on an accepted contribution for a signed-in viewer (user decision of
 * 2026-11-30 in `.scratch/admin-content/spec.md`; the design has no such control). It opens a
 * short dialog asking why, and sends the report to the admins. Not shown to a visitor or on the
 * viewer's own contribution (the server refuses that too).
 */
import { useState, type SubmitEvent } from "react";
import { useTranslation } from "react-i18next";
import { Alert, Button, Field, Modal, useToast } from "../../design-system";
import styles from "./ReportLink.module.css";
import { reportFailure } from "./reportFailure";
import { REASON_MAX, REASON_MIN } from "./suggestionRules";
import type { CommunityContributionData } from "./types";
import { useReportContribution } from "./useReportContribution";

interface ReportLinkProps {
  contribution: Pick<CommunityContributionData, "id" | "title" | "mine">;
  signedIn: boolean;
}

export function ReportLink({ contribution, signedIn }: ReportLinkProps) {
  const { t } = useTranslation("contributions");
  const [open, setOpen] = useState(false);
  if (!signedIn || contribution.mine) return null;
  return (
    <>
      <button
        type="button"
        className={styles.link}
        aria-label={t("report.openNamed", { title: contribution.title })}
        onClick={() => {
          setOpen(true);
        }}
      >
        {t("report.open")}
      </button>
      <Modal
        open={open}
        onClose={() => {
          setOpen(false);
        }}
        title={t("report.title")}
      >
        <ReportForm
          contribution={contribution}
          onClose={() => {
            setOpen(false);
          }}
        />
      </Modal>
    </>
  );
}

/** The reason field and the buttons; mounted only while the dialog is open, so it starts empty each time. */
function ReportForm({ contribution, onClose }: { contribution: ReportLinkProps["contribution"]; onClose: () => void }) {
  const { t } = useTranslation("contributions");
  const toast = useToast();
  const send = useReportContribution(contribution.id);
  const [reason, setReason] = useState("");
  const [tooShort, setTooShort] = useState(false);

  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (send.isPending) return;
    const text = reason.trim();
    setTooShort(text.length < REASON_MIN);
    if (text.length < REASON_MIN) return;
    send.mutate(text, {
      onSuccess: () => {
        onClose();
        toast.show({ message: t("report.sent") });
      },
    });
  };

  const failure = send.isError ? reportFailure(send.error) : null;
  return (
    <form noValidate onSubmit={submit} className={styles.form}>
      <p className={styles.intro}>
        {t("report.intro")} <strong dir="auto">{contribution.title}</strong>
      </p>
      <Field
        as="textarea"
        name="reason"
        rows={3}
        label={t("report.reason")}
        aria-required="true"
        maxLength={REASON_MAX + 40}
        value={reason}
        onChange={(event) => {
          setReason(event.target.value);
        }}
        error={tooShort ? t("report.tooShort", { min: REASON_MIN }) : undefined}
        hint={t("form.counter", { count: reason.length, max: REASON_MAX })}
      />
      {failure ? <Alert tone={failure === "alreadyReported" ? "info" : "error"} title={t(`report.failure.${failure}`)} /> : null}
      <div className={styles.actions}>
        <Button type="submit" size="md" aria-disabled={send.isPending || undefined}>
          {send.isPending ? t("report.sending") : t("report.send")}
        </Button>
        <Button type="button" variant="secondary" size="md" onClick={onClose}>
          {t("form.cancel")}
        </Button>
      </div>
    </form>
  );
}
