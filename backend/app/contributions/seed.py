"""Seed the design's sample contributions (P13, S06) and the demo authors; idempotent.

Rows are inserted only when missing (key `(account, topic, depth, url)`), so a dev vote or a
later review is never overwritten and decision dates stay offsets from the clock at first seed.
Levels (design "level" names) follow the spec: every row uses a depth its topic has (html 3,
javascript 3, git 1, react 2 seeded levels). Nothing is seeded in production.
"""

from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import service
from app.auth.schemas import SignUpForm
from app.contributions.models import Contribution
from app.core import clock
from app.core.settings import get_settings
from app.roadmaps.models import Path, Topic

DEPENDS_ON = ("auth", "roadmaps", "roadmap_map", "trainers")
PATH_SLUG = "web-development"
SAMPLE_URL = "https://example.org/masar/community/{key}"

NEW_AUTHORS = {
    "ahmad@masar.example": "أحمد يوسف",
    "hiba@masar.example": "هبة النجّار",
    "sameer@masar.example": "سامر عيسى",
    "rana@masar.example": "رنا القاسم",
    "salma@masar.example": "سلمى الخطيب",
}


@dataclass(frozen=True)
class Sample:
    """One sample contribution: who, where, what, its state and when it was decided (or sent).

    `age` is how long before seeding the row was decided, or sent when still in review.
    """

    key: str
    email: str
    topic: str
    depth: int
    kind: str
    title: str
    reason: str
    status: str
    age: timedelta
    note: str | None = None
    useful: int = 0


def _days(count: int) -> timedelta:
    return timedelta(days=count)


# design note: P13 card list (accepted, with the owner's note) and S06 rows (Nour's four)
SAMPLES = (
    Sample(
        "async-await",
        "ahmad@masar.example",
        "javascript",
        2,
        "article",
        "شرح مبسّط لـ async/await بالعربية",
        "يشرح الفكرة بأمثلة قصيرة من الحياة اليومية.",
        "accepted",
        _days(2),
        "أوضح شرح عربي رأيته لهذا الموضوع.",
        54,
    ),
    Sample(
        "merge-conflicts",
        "hiba@masar.example",
        "git",
        1,
        "exercise",
        "تمرين: حلّ تعارض دمج خطوة بخطوة",
        "تمرين عملي على أكثر مشكلة تواجه المبتدئين.",
        "accepted",
        _days(7),
        "يغطي أكثر سؤال يصلني عن Git.",
        47,
    ),
    Sample(
        "react-todo",
        "sameer@masar.example",
        "react",
        1,
        "video",
        "بناء قائمة مهام بـ React في 20 دقيقة",
        "فيديو قصير يطبّق ما تعلّمته في الدورة.",
        "accepted",
        _days(14),
        "قصير ومباشر، مناسب بعد الدورة.",
        39,
    ),
    Sample(
        "flexbox-guide",
        "rana@masar.example",
        "html",
        1,
        "article",
        "دليل Flexbox المصوّر بالعربية",
        "رسوم واضحة تشرح كل خاصية بمثال.",
        "accepted",
        _days(21),
        "الرسوم فيه توضّح الفكرة بسرعة.",
        61,
    ),
    Sample(
        "array-exercises",
        "muna@masar.example",
        "javascript",
        2,
        "exercise",
        "عشرة تمارين على المصفوفات مع الحلول",
        "تمارين متدرّجة تثبّت دوال المصفوفات.",
        "accepted",
        _days(30),
        "تمارين متدرّجة وحلول واضحة.",
        22,
    ),
    Sample(
        "js-cheatsheet",
        "rana@masar.example",
        "javascript",
        1,
        "cheatsheet",
        "ورقة مراجعة سريعة لأساسيات JavaScript",
        "تلخّص الأساسيات في صفحة واحدة.",
        "accepted",
        _days(30),
        "مفيدة قبل الانتقال للموضوع التالي.",
        31,
    ),
    Sample(
        "closures",
        "nour@masar.example",
        "javascript",
        3,
        "article",
        "شرح الـ Closures بالأمثلة",
        "أمثلة تدريجية تجعل الفكرة أسهل للمتعلّم.",
        "in_review",
        timedelta(hours=2),
    ),
    Sample(
        "git-cheatsheet",
        "nour@masar.example",
        "git",
        1,
        "cheatsheet",
        "قائمة أوامر Git التي أستخدمها يومياً",
        "أوامري اليومية مرتبة حسب الاستخدام.",
        "accepted",
        _days(5),
        "إضافة ممتازة، شكراً يا نور.",
        18,
    ),
    Sample(
        "react-hooks",
        "nour@masar.example",
        "react",
        1,
        "video",
        "فيديو: React Hooks في 15 دقيقة",
        "يشرح useState و useEffect بسرعة.",
        "changes_requested",
        _days(2),
        "جميل، لكن الفيديو يستخدم إصداراً قديماً. هل تجد نسخة محدّثة؟",
    ),
    Sample(
        "paid-css",
        "nour@masar.example",
        "html",
        2,
        "video",
        "دورة CSS مدفوعة",
        "دورة شاملة في CSS من مدرّس معروف.",
        "declined",
        _days(14),
        "نفضّل المصادر المجانية حتى يصل إليها الجميع.",
    ),
    # a second student with one open request, so the resend journey runs against the real API
    Sample(
        "git-branching",
        "salma@masar.example",
        "git",
        1,
        "article",
        "شرح الفروع في Git بالرسوم",
        "رسوم توضّح كيف تنفصل الفروع وتندمج.",
        "changes_requested",
        _days(3),
        "الشرح جيد، أضيفي مثالاً عن حلّ التعارض.",
    ),
)


def seed(session: Session) -> None:
    """Create the demo authors and the sample contributions of `web-development`."""
    settings = get_settings()
    if settings.is_production:
        return
    accounts = {
        email: _author_id(session, email, settings.demo_account_password)
        for email in {sample.email for sample in SAMPLES}
    }
    topics = _topic_ids(session)
    for sample in SAMPLES:
        _insert_missing(session, sample, accounts[sample.email], topics[sample.topic])


def _author_id(session: Session, email: str, password: str) -> int:
    """The account id of a demo author, created (password hashed) only when missing."""
    existing = service.account_with_email(session, email)
    if existing is not None:
        return existing.id
    name = NEW_AUTHORS[email]
    created = service.create_account(
        session, SignUpForm(display_name=name, email=email, password=password)
    )
    if created is None:
        raise RuntimeError("demo author appeared while seeding")
    return created.id


def _topic_ids(session: Session) -> dict[str, int]:
    rows = session.execute(select(Topic.slug, Topic.id).join(Path).where(Path.slug == PATH_SLUG))
    return {slug: topic_id for slug, topic_id in rows}


def _insert_missing(session: Session, sample: Sample, account_id: int, topic_id: int) -> None:
    url = SAMPLE_URL.format(key=sample.key)
    exists = session.scalar(
        select(Contribution.id).where(
            Contribution.account_id == account_id,
            Contribution.topic_id == topic_id,
            Contribution.depth == sample.depth,
            Contribution.url == url,
        )
    )
    if exists is not None:
        return
    moment = clock.now() - sample.age
    decided = sample.status != "in_review"
    session.add(
        Contribution(
            account_id=account_id,
            topic_id=topic_id,
            depth=sample.depth,
            kind=sample.kind,
            title=sample.title,
            url=url,
            reason=sample.reason,
            status=sample.status,
            reviewer_note=sample.note,
            submitted_at=moment - _days(1) if decided else moment,
            decided_at=moment if decided else None,
            useful_count=sample.useful,
        )
    )
