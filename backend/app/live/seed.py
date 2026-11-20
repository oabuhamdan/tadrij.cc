"""Seed the design's seven sample live sessions (P06, P07, P08) and their prep items."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core import clock
from app.live.models import LiveSession, LiveSessionPrepItem
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer

DEPENDS_ON = ("roadmaps", "trainers")

RECORDING_HOST = "https://www.youtube-nocookie.com/embed"


@dataclass(frozen=True)
class SampleSession:
    """The stored values of one sample session; `prep` holds (Arabic, English) texts.

    Times are Amman wall time (+03:00); join links are placeholders on the platform's host.
    """

    slug: str
    title_ar: str
    title_en: str
    starts_at: str
    minutes: int
    platform: str
    join_url: str
    trainer: str
    path: str
    topic: str
    level: str
    description: tuple[str, str] | None = None
    recording: str | None = None
    prep: tuple[tuple[str, str], ...] = ()


SAMPLE_SESSIONS = (
    SampleSession(
        "html-css-intro",
        "مقدّمة في HTML و CSS",
        "Intro to HTML and CSS",
        "2026-10-15T20:00:00+03:00",
        58,
        "zoom",
        "https://zoom.us/j/1000000001",
        "layla-haddad",
        "web-development",
        "html",
        "essentials",
        (
            "جلسة تطبيقية نبني فيها صفحة ويب بسيطة من الصفر باستخدام HTML ثم نزيّنها بـ CSS.",
            "A hands-on session where we build a simple web page from scratch with HTML and style"
            " it with CSS.",
        ),
        recording=f"{RECORDING_HOST}/sample-html-css",
    ),
    SampleSession(
        "excel-pivot-tables",
        "Excel للمبتدئين: الجداول المحورية",
        "Excel for beginners: pivot tables",
        "2026-10-18T19:00:00+03:00",
        52,
        "zoom",
        "https://zoom.us/j/1000000002",
        "sara-mansour",
        "data-analysis",
        "excel",
        "essentials",
        (
            "نتعلّم كيف نلخّص جدول بيانات كبيراً في دقائق باستخدام الجداول المحورية.",
            "Learn how to summarise a large spreadsheet in minutes with pivot tables.",
        ),
        recording=f"{RECORDING_HOST}/sample-excel-pivot",
    ),
    SampleSession(
        "first-github-repo",
        "أول مستودع لك على GitHub",
        "Your first GitHub repository",
        "2026-10-20T18:30:00+03:00",
        45,
        "zoom",
        "https://zoom.us/j/1000000003",
        "yousef-ali",
        "web-development",
        "git",
        "essentials",
        (
            "ننشئ معاً أول مستودع على GitHub وندفع إليه أول تعديل خطوة بخطوة.",
            "Together we create a first GitHub repository and push a first change, step by step.",
        ),
    ),
    SampleSession(
        "js-qa",
        "جلسة Intro to JavaScript Q&A",
        "Intro to JavaScript Q&A",
        "2026-10-22T20:00:00+03:00",
        60,
        "zoom",
        "https://zoom.us/j/1000000004",
        "layla-haddad",
        "web-development",
        "javascript",
        "essentials",
        (
            "جلسة أسئلة وأجوبة مفتوحة حول أساسيات JavaScript بعد إنهاء دروس المقدمة.",
            "An open question-and-answer session on JavaScript basics after the intro lessons.",
        ),
        prep=(
            (
                "أنهِ دروس JavaScript من 1 إلى 5 في المسار.",
                "Finish lessons 1 to 5 of the JavaScript course.",
            ),
            (
                "جهّز سؤالاً واحداً على الأقل لتطرحه على المدرّبة.",
                "Bring at least one question for the trainer.",
            ),
            (
                "ثبّت تطبيق Zoom على جهازك قبل الجلسة.",
                "Install the Zoom app on your device before the session.",
            ),
        ),
    ),
    SampleSession(
        "sql-joins",
        "شرح عمليات الربط في SQL",
        "SQL joins explained",
        "2026-10-25T19:00:00+03:00",
        45,
        "teams",
        "https://teams.microsoft.com/l/meetup-join/sample-sql-joins",
        "sara-mansour",
        "data-analysis",
        "sql",
        "essentials",
        (
            "نشرح INNER و LEFT و RIGHT JOIN بأمثلة بسيطة على جداول حقيقية.",
            "We explain INNER, LEFT and RIGHT JOIN with simple examples on real tables.",
        ),
    ),
    SampleSession(
        "react-project-review",
        "مراجعة مباشرة لمشروع React",
        "Live React project review",
        "2026-10-28T19:00:00+03:00",
        90,
        "teams",
        "https://teams.microsoft.com/l/meetup-join/sample-react-review",
        "layla-haddad",
        "web-development",
        "react",
        "practitioner",
        (
            "نراجع مشاريع React للمشاركين مباشرة ونعلّق على بنية المكوّنات وجودة الشيفرة.",
            "We review participants' React projects live, with feedback on component structure and"
            " code quality.",
        ),
    ),
    SampleSession(
        "python-data-qa",
        "Python للبيانات: أسئلة وأجوبة",
        "Python for data: Q&A",
        "2026-10-29T20:00:00+03:00",
        60,
        "zoom",
        "https://zoom.us/j/1000000007",
        "reem-zoubi",
        "data-analysis",
        "python",
        "essentials",
        (
            "أسئلة وأجوبة حول استخدام Python لتحليل البيانات مع pandas.",
            "Questions and answers on using Python for data analysis with pandas.",
        ),
    ),
)


def seed(session: Session) -> None:
    """Upsert the sample sessions on `slug` and their prep items on position; idempotent."""
    now = clock.now()
    for sample in SAMPLE_SESSIONS:
        live = session.scalar(select(LiveSession).where(LiveSession.slug == sample.slug))
        if live is None:
            live = LiveSession(slug=sample.slug, created_at=now, updated_at=now)
        _fill(session, live, sample)
        session.add(live)
        session.flush()
        _seed_prep_items(session, live.id, sample)


def _fill(session: Session, live: LiveSession, sample: SampleSession) -> None:
    """Copy the sample's values onto `live`, resolving trainer, path and topic by slug."""
    path_id = session.scalars(select(Path.id).where(Path.slug == sample.path)).one()
    live.title_ar, live.title_en = sample.title_ar, sample.title_en
    live.description_ar = sample.description[0] if sample.description else None
    live.description_en = sample.description[1] if sample.description else None
    live.starts_at = datetime.fromisoformat(sample.starts_at)
    live.duration_minutes = sample.minutes
    live.platform = sample.platform
    live.join_url = sample.join_url
    live.trainer_id = session.scalars(
        select(Trainer.id).where(Trainer.slug == sample.trainer)
    ).one()
    live.path_id = path_id
    live.topic_id = session.scalars(
        select(Topic.id).where(Topic.path_id == path_id, Topic.slug == sample.topic)
    ).one()
    live.level = sample.level
    live.recording_url = sample.recording


def _seed_prep_items(session: Session, session_id: int, sample: SampleSession) -> None:
    """Set the prep items by position and drop any beyond the sample's."""
    session.execute(
        delete(LiveSessionPrepItem).where(
            LiveSessionPrepItem.session_id == session_id,
            LiveSessionPrepItem.position > len(sample.prep),
        )
    )
    for position, (text_ar, text_en) in enumerate(sample.prep, start=1):
        item = session.scalar(
            select(LiveSessionPrepItem).where(
                LiveSessionPrepItem.session_id == session_id,
                LiveSessionPrepItem.position == position,
            )
        )
        if item is None:
            item = LiveSessionPrepItem(session_id=session_id, position=position)
        item.text_ar, item.text_en = text_ar, text_en
        session.add(item)
