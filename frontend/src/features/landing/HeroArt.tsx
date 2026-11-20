/**
 * The hero picture (P01, notes `n_P01` and `n_motion`): a winding trail in the desert, a hiker
 * walking it and three floating sample cards. All decorative and generated (no media); the cards
 * carry generic text, never a real learner, session or date.
 */
import { useId } from "react";
import { useTranslation } from "react-i18next";
import { CheckIcon } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./HeroArt.module.css";

const TRAIL = "M600 520 C 520 480 580 446 470 432 S 320 418 360 382 S 446 334 330 306 S 186 280 162 238";

/** Flag posts along the trail: [x, y, stripes, delay in seconds]. */
const POSTS: readonly (readonly [number, number, number, number])[] = [
  [468, 408, 1, 0.6],
  [358, 358, 2, 0.8],
  [328, 282, 3, 1],
];

export function HeroArt() {
  const { t } = useTranslation("landing");
  const { dir } = useLanguage();
  const maskId = useId();
  const skyId = useId();
  return (
    <div className={styles.art} aria-hidden="true">
      <div className={styles.frame}>
        <svg viewBox="0 0 640 520" className={dir === "ltr" ? styles.mirrored : styles.scene} focusable="false">
          <defs>
            <linearGradient id={skyId} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" className={styles.skyTop} />
              <stop offset="1" className={styles.skyBottom} />
            </linearGradient>
          </defs>
          <rect width="640" height="520" fill={`url(#${skyId})`} />
          <g className={styles.stars}>
            <circle cx="60" cy="50" r="1.6" />
            <circle cx="140" cy="90" r="1.2" />
            <circle cx="230" cy="40" r="1.8" />
            <circle cx="330" cy="80" r="1.2" />
            <circle cx="590" cy="60" r="1.6" />
            <circle cx="400" cy="30" r="1.2" />
            <circle cx="30" cy="140" r="1.2" />
          </g>
          <circle cx="470" cy="160" r="110" className={styles.glow} />
          <circle cx="470" cy="160" r="58" className={styles.sun} />
          <path d="M0 300 L 70 262 L 130 282 L 210 236 L 290 274 L 370 246 L 450 286 L 530 252 L 640 292 L 640 520 L 0 520 Z" className={styles.ridge} />
          <path d="M40 520 L 62 272 Q 66 242 98 238 L 236 234 Q 262 234 268 264 L 300 520 Z" className={styles.rock} />
          <path d="M62 272 Q 66 242 98 238 L 236 234 Q 262 234 268 264 Q 170 282 62 272 Z" className={styles.rockTop} />
          <path d="M424 520 L 452 364 Q 458 334 488 332 L 600 328 Q 630 330 640 354 L 640 520 Z" className={styles.rockFar} />
          <path d="M452 364 Q 458 334 488 332 L 600 328 Q 630 330 640 354 Q 540 370 452 364 Z" className={styles.rockFarTop} />
          <path d="M0 430 C 120 400 240 442 360 420 S 560 392 640 412 L 640 520 L 0 520 Z" className={styles.dune} />
          <path d="M0 482 C 140 452 300 502 460 472 S 600 452 640 462 L 640 520 L 0 520 Z" className={styles.duneNear} />
          <mask id={maskId} maskUnits="userSpaceOnUse" x="0" y="0" width="640" height="520">
            <path d={TRAIL} className={styles.reveal} pathLength={1} />
          </mask>
          <path d={TRAIL} className={styles.trail} mask={`url(#${maskId})`} />
          {POSTS.map(([x, y, stripes, delay]) => (
            <g key={x} className={styles.pop} style={{ animationDelay: `${delay}s` }}>
              <rect x={x} y={y} width="5" height="26" rx="2" className={styles.pole} />
              {Array.from({ length: stripes }, (_, index) => (
                <rect key={index} x={x - 4} y={y + 2 + index * 7} width="13" height="5" rx="2" className={styles.flag} />
              ))}
            </g>
          ))}
          <g className={styles.pop} style={{ animationDelay: "1.2s" }}>
            <rect x="160" y="190" width="4" height="50" rx="2" className={styles.summitPole} />
            <path d="M164 192 L 200 202 L 164 214 Z" className={`${styles.flag} ${styles.wave}`} />
          </g>
          <g className={styles.hikerWalking}>
            <animateMotion dur="18s" repeatCount="indefinite" path={TRAIL} />
            <Hiker />
          </g>
          <g className={styles.hikerStill} transform="translate(360 382)">
            <Hiker />
          </g>
        </svg>
      </div>

      <div className={`${styles.card} ${styles.cardTop}`}>
        <div className={`${styles.float} ${styles.cardBody}`}>
          <span className={styles.tick}>
            <CheckIcon size={18} />
          </span>
          <span className={styles.cardText}>
            <strong>{t("art.finished.title")}</strong>
            <span className={styles.sub}>{t("art.finished.sub")}</span>
          </span>
        </div>
      </div>
      <div className={`${styles.card} ${styles.cardMiddle}`}>
        <div className={`${styles.float} ${styles.cardBody} ${styles.floatLate}`}>
          <span className={styles.live} />
          <span className={styles.cardText}>
            <strong>{t("art.live.title")}</strong>
            <span className={styles.subAmber}>{t("art.live.sub")}</span>
          </span>
        </div>
      </div>
      <div className={`${styles.card} ${styles.cardBottom}`}>
        <div className={`${styles.float} ${styles.depthCard} ${styles.floatLater}`}>
          <span className={styles.depthRow}>
            <span className={styles.depthName}>{t("art.depth.label")}</span>
            <strong>{"35%"}</strong>
          </span>
          <span className={styles.stripes}>
            <span className={styles.stripe} />
            <span className={`${styles.stripe} ${styles.stripeHalf}`} />
            <span className={`${styles.stripe} ${styles.stripeOff}`} />
          </span>
        </div>
      </div>
    </div>
  );
}

/** The hiker, drawn around the origin so it can sit at any point of the trail. */
function Hiker() {
  return (
    <>
      <ellipse cx="0" cy="0" rx="9" ry="3" className={styles.shadow} />
      <path d="M-3 0 L -1 -12 M3 0 L 1 -12" className={styles.legs} />
      <rect x="-6" y="-26" width="12" height="15" rx="5" className={styles.body} />
      <rect x="2" y="-25" width="8" height="11" rx="3" className={styles.pack} />
      <circle cx="0" cy="-32" r="5.5" className={styles.head} />
      <path d="M-5.5 -33 C -5 -39 5 -39 5.5 -33 Z" className={styles.hair} />
    </>
  );
}
