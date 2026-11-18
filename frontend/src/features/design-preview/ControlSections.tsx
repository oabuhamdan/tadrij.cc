/** Preview of the controls: buttons, tags, cards, field and alerts. */
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Alert, Button, ButtonLink, Card, ChevronForward, Field, IconButton, MapIcon, Tag } from "../../design-system";
import styles from "./DesignPreview.module.css";
import { PreviewSection } from "./PreviewSection";

/** Every button variant and size, the locked state and the icon button. */
export function ButtonsSection() {
  const { t } = useTranslation();
  return (
    <PreviewSection id="preview-buttons" title={t("design-preview:buttons.title")}>
      <div className={styles.row}>
        <ButtonLink to="/design-system" arrow>
          {t("design-preview:buttons.primary")}
        </ButtonLink>
        <Button variant="secondary" icon={<MapIcon />}>
          {t("design-preview:buttons.secondary")}
        </Button>
        <Button variant="accent">{t("design-preview:buttons.accent")}</Button>
        <Button variant="contribute">{t("design-preview:buttons.contribute")}</Button>
        <Button disabled>{t("design-system:locked")}</Button>
        <IconButton label={t("design-preview:buttons.next")}>
          <ChevronForward size={20} />
        </IconButton>
      </div>
      <div className={styles.row}>
        <Button size="md">{t("design-preview:buttons.medium")}</Button>
        <Button size="md" variant="secondary">
          {t("design-preview:buttons.medium")}
        </Button>
        <Button size="sm" variant="secondary">
          {t("design-preview:buttons.small")}
        </Button>
        <Button size="sm" variant="danger-text">
          {t("design-preview:buttons.danger")}
        </Button>
      </div>
    </PreviewSection>
  );
}

/** The five tag tones. */
export function TagsSection() {
  const { t } = useTranslation();
  return (
    <PreviewSection id="preview-tags" title={t("design-preview:tags.title")}>
      <div className={styles.row}>
        <Tag tone="level">{t("design-preview:tags.level")}</Tag>
        <Tag tone="owner">{t("design-preview:tags.owner")}</Tag>
        <Tag tone="live">{t("design-preview:tags.live")}</Tag>
        <Tag tone="soon">{t("design-preview:tags.soon")}</Tag>
        <Tag tone="accepted">{t("design-preview:tags.accepted")}</Tag>
      </div>
    </PreviewSection>
  );
}

/** A linked card (one link) and a plain card that lifts. */
export function CardsSection() {
  const { t } = useTranslation();
  return (
    <PreviewSection id="preview-cards" title={t("design-preview:cards.title")}>
      <div className={styles.grid}>
        <Card to="/design-system" radius="card-lg">
          <span className={styles.cardBody}>
            <strong className={styles.cardTitle}>{t("design-preview:cards.linkTitle")}</strong>
            <span>{t("design-preview:cards.linkBody")}</span>
          </span>
        </Card>
        <Card interactive>
          <div className={styles.cardBody} data-testid="lift-card">
            <strong className={styles.cardTitle}>{t("design-preview:cards.plainTitle")}</strong>
            <span>{t("design-preview:cards.plainBody")}</span>
          </div>
        </Card>
      </div>
    </PreviewSection>
  );
}

/** A small form: submitting it empty shows the field error, as a real form would. */
export function FieldSection() {
  const { t } = useTranslation();
  const [title, setTitle] = useState("");
  const [checked, setChecked] = useState(false);
  const error = checked && title.trim() === "" ? t("app:fieldErrors.missing") : undefined;
  const onSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setChecked(true);
  };
  return (
    <PreviewSection id="preview-field" title={t("design-preview:field.title")}>
      <form className={styles.form} noValidate onSubmit={onSubmit}>
        <Field
          label={t("design-preview:field.label")}
          placeholder={t("design-preview:field.placeholder")}
          hint={t("design-preview:field.hint")}
          error={error}
          required
          maxLength={120}
          value={title}
          onChange={(event) => {
            setTitle(event.target.value);
          }}
        />
        <Field as="select" label={t("design-preview:field.levelLabel")} defaultValue="beginner">
          <option value="beginner">{t("design-preview:field.levelBeginner")}</option>
          <option value="advanced">{t("design-preview:field.levelAdvanced")}</option>
        </Field>
        <div className={styles.row}>
          <Button type="submit" size="md">
            {t("design-preview:field.submit")}
          </Button>
          {checked && !error ? <span>{t("design-preview:field.valid")}</span> : null}
        </div>
      </form>
    </PreviewSection>
  );
}

/** The four alert tones. */
export function AlertsSection() {
  const { t } = useTranslation();
  return (
    <PreviewSection id="preview-alerts" title={t("design-preview:alerts.title")}>
      <div className={styles.stack}>
        <Alert tone="info" title={t("design-preview:alerts.info")} />
        <Alert tone="success" title={t("design-preview:alerts.success")} />
        <Alert tone="warning" title={t("design-preview:alerts.warning")} />
        <Alert tone="error" title={t("design-preview:alerts.error")} />
      </div>
    </PreviewSection>
  );
}
