/**
 * The ten topic drawings of the `Thumb` board (viewBox 320x180), one per kind, with fills from
 * palette tokens through `TopicIllustration.module.css`. Pictures only: no behaviour, no copy.
 */
import type { ReactElement } from "react";
import s from "./TopicIllustration.module.css";

export const TOPIC_KINDS = ["web", "js", "git", "react", "node", "sql", "python", "bi", "mobile", "deploy"] as const;
export type TopicKind = (typeof TOPIC_KINDS)[number];

// Glyphs drawn inside the pictures (part of the artwork, not copy; always left to right).
const CODE_TAG = "</>";
const JS = "JS";
const BRACE_OPEN = "{";
const BRACE_CLOSE = "}";
const PROMPT = ">>> df.plot()";

const web = (
  <g>
    <rect x="64" y="34" width="192" height="116" rx="12" className={s.white} />
    <rect x="64" y="34" width="192" height="22" rx="12" className={s.mist} />
    <circle cx="80" cy="45" r="4" className={s.amber} />
    <circle cx="93" cy="45" r="4" className={s.mistStrong} />
    <circle cx="106" cy="45" r="4" className={s.mistStrong} />
    <rect x="82" y="70" width="70" height="44" rx="8" className={s.brand} />
    <rect x="162" y="70" width="76" height="8" rx="4" className={s.mistStrong} />
    <rect x="162" y="86" width="56" height="8" rx="4" className={s.mistStrong} />
    <rect x="162" y="102" width="66" height="8" rx="4" className={s.amber} />
    <rect x="82" y="124" width="156" height="12" rx="6" className={s.neutral} />
    <text x="117" y="98" textAnchor="middle" className={`${s.mono} ${s.white}`} fontSize="18" fontWeight="700">
      {CODE_TAG}
    </text>
  </g>
);

const js = (
  <g>
    <rect x="120" y="44" width="80" height="80" rx="18" transform="rotate(-6 160 84)" className={s.amber} />
    <text x="160" y="100" textAnchor="middle" className={`${s.sans} ${s.ink}`} fontSize="38" fontWeight="800">
      {JS}
    </text>
    <text x="78" y="110" textAnchor="middle" className={`${s.mono} ${s.white}`} fontSize="64" fontWeight="700" opacity="0.85">
      {BRACE_OPEN}
    </text>
    <text x="242" y="110" textAnchor="middle" className={`${s.mono} ${s.white}`} fontSize="64" fontWeight="700" opacity="0.85">
      {BRACE_CLOSE}
    </text>
    <rect x="96" y="140" width="128" height="10" rx="5" className={s.white} opacity="0.35" />
  </g>
);

const git = (
  <g strokeLinecap="round">
    <path d="M50 110 L 270 110" fill="none" className={s.lineWhite} strokeWidth="6" />
    <path d="M110 110 C 130 60 170 60 190 60 C 210 60 220 80 230 110" fill="none" className={s.lineAmber} strokeWidth="6" />
    <circle cx="70" cy="110" r="11" className={`${s.ink} ${s.lineWhite}`} strokeWidth="5" />
    <circle cx="110" cy="110" r="11" className={`${s.ink} ${s.lineWhite}`} strokeWidth="5" />
    <circle cx="160" cy="62" r="11" className={`${s.ink} ${s.lineAmber}`} strokeWidth="5" />
    <circle cx="200" cy="62" r="11" className={`${s.ink} ${s.lineAmber}`} strokeWidth="5" />
    <circle cx="230" cy="110" r="13" className={`${s.amber} ${s.lineWhite}`} strokeWidth="5" />
    <circle cx="262" cy="110" r="11" className={`${s.ink} ${s.lineWhite}`} strokeWidth="5" />
  </g>
);

const react = (
  <g fill="none" strokeWidth="6">
    <ellipse cx="160" cy="90" rx="78" ry="28" className={s.lineWhite} />
    <ellipse cx="160" cy="90" rx="78" ry="28" transform="rotate(60 160 90)" className={s.lineWhite} />
    <ellipse cx="160" cy="90" rx="78" ry="28" transform="rotate(-60 160 90)" className={s.lineAmber} />
    <circle cx="160" cy="90" r="13" className={s.amber} />
  </g>
);

const node = (
  <g>
    <rect x="92" y="34" width="136" height="32" rx="10" className={s.white} />
    <rect x="92" y="74" width="136" height="32" rx="10" className={s.white} opacity="0.85" />
    <rect x="92" y="114" width="136" height="32" rx="10" className={s.white} opacity="0.7" />
    <circle cx="110" cy="50" r="5" className={s.amber} />
    <circle cx="110" cy="90" r="5" className={s.brand} />
    <circle cx="110" cy="130" r="5" className={s.brand} />
    <rect x="126" y="46" width="70" height="8" rx="4" className={s.mistStrong} />
    <rect x="126" y="86" width="56" height="8" rx="4" className={s.mistStrong} />
    <rect x="126" y="126" width="80" height="8" rx="4" className={s.mistStrong} />
    <path d="M240 50 C 270 50 270 130 240 130" fill="none" className={s.lineAmber} strokeWidth="4" strokeDasharray="2 8" strokeLinecap="round" />
  </g>
);

const sql = (
  <g>
    <rect x="70" y="36" width="180" height="110" rx="12" className={s.white} />
    <rect x="70" y="36" width="180" height="26" rx="12" className={s.amber} />
    <path d="M70 90 L 250 90 M70 118 L 250 118 M130 62 L 130 146 M190 62 L 190 146" fill="none" className={s.lineNeutral} strokeWidth="2" />
    <rect x="140" y="98" width="40" height="12" rx="6" className={s.brand} />
    <circle cx="262" cy="134" r="22" className={s.ink} />
    <circle cx="258" cy="130" r="9" fill="none" className={s.lineWhite} strokeWidth="4" />
    <path d="M265 137 L 273 145" className={s.lineWhite} strokeWidth="4" strokeLinecap="round" />
  </g>
);

const python = (
  <g>
    <rect x="60" y="36" width="200" height="112" rx="12" className={s.ink} />
    <text x="80" y="62" className={`${s.mono} ${s.amber}`} fontSize="14" fontWeight="700">
      {PROMPT}
    </text>
    <path
      d="M80 130 L 120 112 L 150 120 L 190 86 L 240 74"
      fill="none"
      className={s.lineWhite}
      strokeWidth="4"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <circle cx="120" cy="112" r="5" className={s.amber} />
    <circle cx="190" cy="86" r="5" className={s.amber} />
    <circle cx="240" cy="74" r="6" className={s.amber} />
  </g>
);

const bi = (
  <g>
    <rect x="70" y="110" width="26" height="40" rx="6" className={s.white} opacity="0.7" />
    <rect x="106" y="88" width="26" height="62" rx="6" className={s.white} opacity="0.8" />
    <rect x="142" y="64" width="26" height="86" rx="6" className={s.white} opacity="0.9" />
    <rect x="178" y="40" width="26" height="110" rx="6" className={s.amber} />
    <circle cx="248" cy="70" r="30" fill="none" className={s.lineWhite} strokeWidth="14" opacity="0.5" />
    <path d="M248 40 A 30 30 0 0 1 276 80" fill="none" className={s.lineAmber} strokeWidth="14" />
  </g>
);

const mobile = (
  <g>
    <rect x="128" y="22" width="64" height="136" rx="14" className={s.white} />
    <rect x="138" y="40" width="44" height="30" rx="6" className={s.brand} />
    <rect x="138" y="78" width="44" height="8" rx="4" className={s.mistStrong} />
    <rect x="138" y="92" width="32" height="8" rx="4" className={s.mistStrong} />
    <rect x="138" y="118" width="44" height="18" rx="9" className={s.amber} />
    <rect x="150" y="146" width="20" height="4" rx="2" className={s.neutralStrong} />
  </g>
);

const deploy = (
  <g>
    <path d="M160 34 C 186 48 196 82 188 112 L 132 112 C 124 82 134 48 160 34 Z" className={s.white} />
    <circle cx="160" cy="72" r="11" className={s.brand} />
    <path d="M132 112 L 116 130 L 138 124 Z M188 112 L 204 130 L 182 124 Z" className={s.amber} />
    <path d="M146 120 C 150 140 170 140 174 120" className={s.amber} />
    <path d="M60 150 C 110 130 210 130 260 150" fill="none" className={s.lineWhite} strokeWidth="3" strokeDasharray="2 8" opacity="0.6" />
  </g>
);

export const TOPIC_DRAWINGS: Record<TopicKind, ReactElement> = { web, js, git, react, node, sql, python, bi, mobile, deploy };
