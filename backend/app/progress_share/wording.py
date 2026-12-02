"""What a progress card says, in both site languages: one headline for the page title, the
share preview and the page body. Gender-neutral in Arabic on purpose (no verb that agrees with
the learner)."""

from app.onboarding.schemas import Depth
from app.seo.brand import Lang

LEVEL_NAMES: dict[Lang, dict[Depth, str]] = {
    "ar": {
        Depth.essentials: "الأساسيات",
        Depth.practitioner: "الممارس",
        Depth.mastery: "الإتقان",
    },
    "en": {
        Depth.essentials: "Essentials",
        Depth.practitioner: "Practitioner",
        Depth.mastery: "Mastery",
    },
}
REACHED: dict[Lang, str] = {
    "ar": "{name} · مستوى {level} في {path}",
    "en": "{name} reached {level} in {path}",
}
PERCENT: dict[Lang, str] = {
    "ar": "{name} · {percent}% من {path}",
    "en": "{name} is {percent}% through {path}",
}
DESCRIPTION: dict[Lang, str] = {
    "ar": "بطاقة تقدّم شاركها صاحبها: الاسم الأول والمسار والمستوى فقط.",
    "en": "A progress card shared by the learner: first name, path and level only.",
}


def headline(lang: Lang, first_name: str, reached: Depth | None, percent: int, path: str) -> str:
    """ "<name> reached <Level> in <path>", or "<name> is <n>% through <path>" before a level."""
    if reached is not None:
        template, level = REACHED[lang], LEVEL_NAMES[lang][reached]
        return template.format(name=first_name, level=level, path=path)
    return PERCENT[lang].format(name=first_name, percent=percent, path=path)
