/** One language's block of the share kit: link, preview image with download, and the suggested post. */
import { useId, useState } from "react";
import { useTranslation } from "react-i18next";
import type { Language } from "../../i18n/language";
import { taggedAddress } from "./shareUrls";
import styles from "./ShareKit.module.css";
import { useCopy } from "./useCopy";

interface KitLanguageProps {
  language: Language;
  slug: string;
  title: string;
  brandName: string;
  /** The canonical address in this language, untagged. */
  address: string;
}

/** A read-only field with a copy button; the field stays selectable when the clipboard is blocked. */
function CopyField({ label, value, multiline, dir }: { label: string; value: string; multiline?: boolean; dir: "ltr" | "rtl" }) {
  const { t } = useTranslation("share");
  const id = useId();
  const { state, copy } = useCopy();
  const common = {
    id,
    readOnly: true,
    value,
    dir,
    className: styles.field,
    onFocus: (event: { currentTarget: { select: () => void } }) => {
      event.currentTarget.select();
    },
  };
  return (
    <div className={styles.copyBlock}>
      <label htmlFor={id} className={styles.fieldLabel}>
        {label}
      </label>
      <div className={styles.copyRow}>
        {multiline ? <textarea rows={4} {...common} /> : <input {...common} />}
        <button type="button" className={styles.copyButton} onClick={() => void copy(value)}>
          {t("copy")}
          <span className="visually-hidden"> {label}</span>
        </button>
      </div>
      <p role="status" className={state === "idle" ? "visually-hidden" : styles.status}>
        {state === "copied" ? t("copied") : state === "blocked" ? t("blocked") : ""}
      </p>
    </div>
  );
}

export function KitLanguage({ language, slug, title, brandName, address }: KitLanguageProps) {
  const { t } = useTranslation("share");
  const [imageFailed, setImageFailed] = useState(false);
  const link = taggedAddress(address, "copy");
  const post = t("kit.post", { lng: language, title, brand: brandName, url: link });
  const image = `/api/seo/og/path/${slug}.png?lang=${language}`;
  const languageName = t(`kit.language.${language}`);
  return (
    <section className={styles.language} aria-label={languageName}>
      <h3 className={styles.languageTitle}>{languageName}</h3>
      <CopyField label={t("kit.linkLabel", { language: languageName })} value={link} dir="ltr" />
      {imageFailed ? (
        <p className={styles.note}>{t("kit.imageFailed")}</p>
      ) : (
        <figure className={styles.figure}>
          <img
            className={styles.image}
            src={image}
            width={1200}
            height={630}
            alt={t("kit.imageAlt", { language: languageName, title })}
            onError={() => {
              setImageFailed(true);
            }}
          />
          <a className={styles.download} href={image} download={`${slug}-${language}.png`}>
            {t("kit.download")}
            <span className="visually-hidden"> {languageName}</span>
          </a>
        </figure>
      )}
      <CopyField label={t("kit.postLabel", { language: languageName })} value={post} multiline dir={language === "ar" ? "rtl" : "ltr"} />
    </section>
  );
}
