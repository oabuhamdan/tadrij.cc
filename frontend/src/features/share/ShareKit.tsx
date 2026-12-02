/**
 * The owner's share kit on the overview (spec "Feature 2 share-previews"; O01): for a live path, the
 * public link, the preview image and a ready post in each language, with copy buttons and the Share
 * menu. A draft or coming-soon path has no public page, so the kit explains why it is hidden.
 */
import { useTranslation } from "react-i18next";
import { Card } from "../../design-system";
import { LANGUAGES } from "../../i18n/language";
import { useLanguage } from "../../i18n/useLanguage";
import { useSiteQuery } from "../seo/useBrand";
import { KitLanguage } from "./KitLanguage";
import { canonicalShareAddress } from "./shareUrls";
import styles from "./ShareKit.module.css";
import { ShareMenu } from "./ShareMenu";

interface ShareKitProps {
  path: {
    slug: string;
    status: "draft" | "coming_soon" | "live";
    title: { ar: string; en: string };
  };
}

export function ShareKit({ path }: ShareKitProps) {
  const { t } = useTranslation("share");
  const { lang } = useLanguage();
  const site = useSiteQuery().data;
  const base = site?.public_base_url;

  if (path.status !== "live") {
    return (
      <Card className={styles.kit}>
        <h2 className={styles.title}>{t("kit.title")}</h2>
        <p className={styles.note}>{t(`kit.hidden.${path.status}`)}</p>
      </Card>
    );
  }
  if (!site || !base) return null;

  const pathname = `/roadmaps/${path.slug}`;
  return (
    <Card className={styles.kit}>
      <div className={styles.head}>
        <div>
          <h2 className={styles.title}>{t("kit.title")}</h2>
          <p className={styles.note}>{t("kit.intro")}</p>
        </div>
        <ShareMenu
          address={canonicalShareAddress(base, pathname, lang)}
          text={t("text.path", { title: path.title[lang] })}
          subject={path.title[lang]}
        />
      </div>
      <div className={styles.languages}>
        {LANGUAGES.map((language) => (
          <KitLanguage
            key={language}
            language={language}
            slug={path.slug}
            title={path.title[language]}
            brandName={site.brand.name[language]}
            address={canonicalShareAddress(base, pathname, language)}
          />
        ))}
      </div>
    </Card>
  );
}
