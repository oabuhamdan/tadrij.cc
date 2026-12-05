"""What a public page says: the content read from the database, in the page's language.

Each loader runs a fixed number of indexed queries (never one per topic or row) and returns a
`PageContent`, or the status of a page that is not public: 404 (unknown, or coming soon) or 410
(a draft path, an unpublished course). Only public rows are ever read into a page.
"""

from dataclasses import dataclass, replace
from datetime import datetime

from sqlalchemy import Interval, func, select
from sqlalchemy.orm import Session

from app.contributions.models import Contribution
from app.core import clock
from app.core.settings import Settings
from app.courses.models import Course, Lesson
from app.fields.models import Field
from app.live.models import LiveSession
from app.progress_share import service as progress_service
from app.progress_share import wording
from app.roadmap_map import levels
from app.roadmap_map.models import TopicLevel, TopicProfile
from app.roadmaps.models import Path, Topic
from app.roadmaps.reserved import RESERVED_TOPIC_SLUG
from app.seo.brand import Brand, Lang
from app.seo.routes import STATIC_PAGES, Route
from app.seo.words import WORDS, Words
from app.site_sections.service import hidden_sections
from app.trainers.models import Trainer

LIST_CAP = 50  # children listed on a list page; the sitemap carries everything
COMMUNITY_PER_LEVEL = 5  # accepted contributions listed per level of a topic page
PUBLIC_PATH_STATUSES = ("live", "coming_soon")  # roadmaps.service.PUBLIC_STATUSES


@dataclass(frozen=True)
class Item:
    """A link: a language-neutral site path (maybe with a query), its text and a short note."""

    path: str
    title: str
    note: str = ""


@dataclass(frozen=True)
class Section:
    """A heading with a paragraph and bullets, all plain text (a level of a topic page)."""

    heading: str
    text: str = ""
    bullets: tuple[str, ...] = ()


@dataclass(frozen=True)
class PageContent:
    """Everything the body, the head and the structured data are built from."""

    title: str  # the page title before the brand is appended
    heading: str
    summary: str
    crumbs: tuple[Item, ...] = ()  # the parents then the page itself; Home is implied
    paragraphs: tuple[str, ...] = ()
    facts: tuple[tuple[str, str], ...] = ()
    owner: Item | None = None
    owner_label: str = ""  # "Path owner" or "Trainer"
    items_heading: str = ""
    items: tuple[Item, ...] = ()
    job_title: str = ""  # trainer pages: the role, for the `Person` data
    sections: tuple[Section, ...] = ()  # topic pages: one per written level, then community


Outcome = PageContent | int  # an int is the status of a page that is not public


def _text(row: object, name: str, lang: Lang) -> str:
    """The `<name>_ar` or `<name>_en` column of `row`."""
    value: str = getattr(row, f"{name}_{lang}")
    return value


def _section(words: Words, name: str) -> Item:
    labels = {
        "roadmaps": words.roadmaps,
        "trainers": words.trainers,
        "courses": words.courses,
        "live": words.live,
    }
    return Item(f"/{name}", labels[name])


def _when(starts_at: datetime) -> str:
    """A session start as `2026-10-21 18:00 (Asia/Amman)` in the platform zone."""
    local = starts_at.astimezone(clock.zone())
    return f"{local:%Y-%m-%d %H:%M} ({clock.zone().key})"


def load_content(
    session: Session,
    route: Route,
    topic: str | None,
    brand: Brand,
    settings: Settings,
) -> Outcome:
    """The content of `route`, or the status it must answer instead of 200."""
    if route.kind == "static":
        return _static(session, route, brand, settings)
    if route.kind == "path":
        return _path(session, route)
    if route.kind == "topic":
        return _topic(session, route)
    if route.kind == "card":
        return _progress_card(session, route)
    if route.kind == "trainer":
        return _trainer(session, route)
    if route.kind == "course":
        return _course(session, route)
    return _live_session(session, route)


def _progress_card(session: Session, route: Route) -> Outcome:
    """A shared progress card: first name, level or percent and path; 404 for an unknown or
    revoked token or a path that is no longer live (nothing else about the learner is read)."""
    assert route.slug is not None
    card = progress_service.public_card(session, route.slug)
    if card is None:
        return 404
    lang = route.lang
    path_title = card.path.title.ar if lang == "ar" else card.path.title.en
    headline = wording.headline(lang, card.first_name, card.reached_depth, card.percent, path_title)
    return PageContent(title=headline, heading=headline, summary=wording.DESCRIPTION[lang])


def _static(
    session: Session,
    route: Route,
    brand: Brand,
    settings: Settings,
) -> PageContent:
    """A page with a fixed title and description; list pages add their first 50 children.

    For legal pages (privacy and terms), add a draft prefix to the description when
    LEGAL_REVIEWED is false.
    """
    lang, words = route.lang, WORDS[route.lang]
    page = STATIC_PAGES[route.name]
    title = page.title_ar if lang == "ar" else page.title_en
    description = page.description_ar if lang == "ar" else page.description_en

    if route.name in ("privacy", "terms") and not settings.legal_reviewed:
        description = f"{'مسودة: ' if lang == 'ar' else 'Draft: '}{description}"

    content = PageContent(
        title=title,
        heading=brand.name(lang) if not route.name else title,
        summary=description or brand.tagline(lang),
        crumbs=(Item(route.path, title),) if route.name else (),
    )
    items = _static_items(session, route.name, lang, words)
    if items is None:
        return content
    return replace(content, items_heading=title if route.name else words.explore, items=items)


def _static_items(session: Session, name: str, lang: Lang, words: Words) -> tuple[Item, ...] | None:
    """The children a static page lists (home: the sections), or `None` for a leaf page."""
    if name == "":
        return _home_items(session, words)
    if name == "roadmaps":
        return _path_items(session, lang)
    if name == "trainers":
        return _trainer_items(session, lang)
    if name == "courses":
        return _course_items(session, lang)
    if name == "live":
        return _session_items(session, lang)
    return None


def _home_items(session: Session, words: Words) -> tuple[Item, ...]:
    """The home page's section links, without hidden sections (ADR 0015)."""
    hidden = {key.value for key in hidden_sections(session)}
    names = ("roadmaps", "trainers", "courses", "live")
    return tuple(_section(words, name) for name in names if name not in hidden)


def _path_items(session: Session, lang: Lang) -> tuple[Item, ...]:
    paths = session.scalars(
        select(Path)
        .where(Path.status == "live")
        .order_by(Path.display_order, Path.slug)
        .limit(LIST_CAP)
    ).all()
    return tuple(
        Item(f"/roadmaps/{p.slug}", _text(p, "title", lang), _text(p, "summary", lang))
        for p in paths
    )


def _trainer_items(session: Session, lang: Lang) -> tuple[Item, ...]:
    trainers = session.scalars(
        select(Trainer)
        .where(Trainer.listed)
        .order_by(Trainer.display_order, Trainer.slug)
        .limit(LIST_CAP)
    ).all()
    return tuple(
        Item(f"/trainers/{t.slug}", _text(t, "name", lang), _text(t, "role", lang))
        for t in trainers
    )


def _course_items(session: Session, lang: Lang) -> tuple[Item, ...]:
    courses = session.scalars(
        select(Course)
        .where(Course.status == "published")
        .order_by(Course.display_order, Course.slug)
        .limit(LIST_CAP)
    ).all()
    return tuple(
        Item(f"/courses/{c.slug}", _text(c, "title", lang), _text(c, "summary", lang))
        for c in courses
    )


def _session_items(session: Session, lang: Lang) -> tuple[Item, ...]:
    ends_at = LiveSession.starts_at + func.make_interval(
        0, 0, 0, 0, 0, LiveSession.duration_minutes, type_=Interval
    )
    rows = session.execute(
        select(LiveSession, Trainer)
        .join(Path, Path.id == LiveSession.path_id)
        .join(Trainer, Trainer.id == LiveSession.trainer_id)
        .where(Path.status.in_(PUBLIC_PATH_STATUSES), ends_at > clock.now())
        .order_by(LiveSession.starts_at, LiveSession.slug)
        .limit(LIST_CAP)
    ).all()
    return tuple(
        Item(
            f"/live/{live.slug}",
            _text(live, "title", lang),
            f"{_when(live.starts_at)} · {_text(trainer, 'name', lang)}",
        )
        for live, trainer in rows
    )


def _live_path(session: Session, slug: str | None) -> tuple[Path, Field, Trainer | None] | int:
    """The live path with its field and owner, or the status it answers: 404 for an unknown
    or coming-soon path, 410 for a draft (one query)."""
    row = session.execute(
        select(Path, Field, Trainer)
        .join(Field, Field.id == Path.field_id)
        .outerjoin(Trainer, Trainer.id == Path.owner_id)
        .where(Path.slug == slug)
    ).one_or_none()
    if row is None or row[0].status == "coming_soon":
        return 404
    if row[0].status != "live":
        return 410
    return row[0], row[1], row[2]


def _path(session: Session, route: Route) -> Outcome:
    """A live path with its topics on the default (Essentials) map, in route order, each linking
    to its topic page; a topic that appears from a deeper depth still has its own page."""
    lang, words = route.lang, WORDS[route.lang]
    found = _live_path(session, route.slug)
    if isinstance(found, int):
        return found
    path, field, owner = found
    stops = session.execute(
        select(Topic, TopicProfile.description_ar, TopicProfile.description_en)
        .outerjoin(TopicProfile, TopicProfile.topic_id == Topic.id)
        .where(Topic.path_id == path.id, Topic.kind == "topic", Topic.from_depth == 1)
        .order_by(Topic.step, Topic.step_position)
    ).all()
    path_title = _text(path, "title", lang)
    items = tuple(
        Item(
            f"{route.path}/{stop.slug}",
            _text(stop, "title", lang),
            (description_ar if lang == "ar" else description_en) or "",
        )
        for stop, description_ar, description_en in stops
    )
    return PageContent(
        title=path_title,
        heading=path_title,
        summary=_text(path, "summary", lang),
        crumbs=(_section(words, "roadmaps"), Item(route.path, path_title)),
        facts=((words.field, _text(field, "name", lang)),),
        owner=_owner_item(owner, lang),
        owner_label=words.owner,
        items_heading=words.topics,
        items=items,
    )


def _topic(session: Session, route: Route) -> Outcome:
    """A topic page (ADR 0014): every written level of a topic of a live path, with its
    accepted community resources. 404 for a fork, a milestone or an unknown topic."""
    lang, words = route.lang, WORDS[route.lang]
    found = _live_path(session, route.slug)
    if isinstance(found, int):
        return found
    path, field, owner = found
    row = session.execute(
        select(Topic, TopicProfile.description_ar, TopicProfile.description_en)
        .outerjoin(TopicProfile, TopicProfile.topic_id == Topic.id)
        .where(Topic.path_id == path.id, Topic.slug == route.child)
    ).one_or_none()
    if row is None or row[0].kind != "topic" or route.child == RESERVED_TOPIC_SLUG:
        return 404
    topic, description_ar, description_en = row
    written = levels.topic_levels(session, topic.id)
    sections = _level_sections(session, topic, written, lang) + _community_sections(
        session, topic, lang
    )
    path_title, topic_title = _text(path, "title", lang), _text(topic, "title", lang)
    first_summary = _text(written[0], "summary", lang) if written else ""
    summary = (description_ar if lang == "ar" else description_en) or first_summary
    return PageContent(
        title=f"{topic_title} · {path_title}",
        heading=topic_title,
        summary=summary or _text(path, "summary", lang),
        crumbs=(
            _section(words, "roadmaps"),
            Item(f"/roadmaps/{path.slug}", path_title),
            Item(route.path, topic_title),
        ),
        facts=((words.field, _text(field, "name", lang)),),
        owner=_owner_item(owner, lang),
        owner_label=words.owner,
        sections=sections,
    )


def _level_sections(
    session: Session, topic: Topic, written: list[TopicLevel], lang: Lang
) -> tuple[Section, ...]:
    """One section per written level: summary, then outcomes, then resource titles (two
    queries for all levels)."""
    if not written:
        return ()
    words = WORDS[lang]
    ids = [level.id for level in written]
    outcomes = levels.level_outcomes(session, ids)
    resources = levels.level_resources(session, ids)
    sections = []
    for level in written:
        bullets = [getattr(outcome, lang) for outcome in outcomes.get(level.id, [])]
        bullets += [
            f"{_text(r, 'title', lang)} ({words.kinds[r.kind]})"
            for r in resources
            if r.level_id == level.id
        ]
        heading = words.hours.format(depth=words.depths[level.depth - 1], n=level.hours)
        sections.append(Section(heading, _text(level, "summary", lang), tuple(bullets)))
    return tuple(sections)


def _community_sections(session: Session, topic: Topic, lang: Lang) -> tuple[Section, ...]:
    """ "From the community" per level: titles of accepted, not hidden contributions as plain
    text, newest decision first, at most `COMMUNITY_PER_LEVEL` each (one query)."""
    words = WORDS[lang]
    rank = (
        func.row_number()
        .over(
            partition_by=Contribution.depth,
            order_by=(Contribution.decided_at.desc(), Contribution.id.desc()),
        )
        .label("rank")
    )
    ranked = (
        select(Contribution.depth, Contribution.title, rank)
        .where(
            Contribution.topic_id == topic.id,
            Contribution.status == "accepted",
            Contribution.hidden_at.is_(None),
        )
        .subquery()
    )
    rows = session.execute(
        select(ranked.c.depth, ranked.c.title)
        .where(ranked.c.rank <= COMMUNITY_PER_LEVEL)
        .order_by(ranked.c.depth, ranked.c.rank)
    ).all()
    titles: dict[int, list[str]] = {}
    for depth, title in rows:
        titles.setdefault(depth, []).append(title)
    return tuple(
        Section(words.community.format(depth=words.depths[depth - 1]), bullets=tuple(found))
        for depth, found in titles.items()
    )


def _owner_item(owner: Trainer | None, lang: Lang) -> Item | None:
    if owner is None or not owner.listed:  # an unlisted profile has no public page to link
        return None
    return Item(f"/trainers/{owner.slug}", _text(owner, "name", lang), _text(owner, "role", lang))


def _trainer(session: Session, route: Route) -> Outcome:
    """A trainer's public profile with the live paths they own."""
    lang, words = route.lang, WORDS[route.lang]
    row = session.execute(
        select(Trainer, Field)
        .join(Field, Field.id == Trainer.field_id)
        .where(Trainer.slug == route.slug, Trainer.listed)
    ).one_or_none()
    if row is None:
        return 404
    trainer, field = row
    owned = session.scalars(
        select(Path)
        .where(Path.owner_id == trainer.id, Path.status == "live")
        .order_by(Path.display_order, Path.slug)
        .limit(LIST_CAP)
    ).all()
    name, role = _text(trainer, "name", lang), _text(trainer, "role", lang)
    return PageContent(
        title=name,
        heading=name,
        summary=_text(trainer, "bio", lang) or role,
        crumbs=(_section(words, "trainers"), Item(route.path, name)),
        facts=((words.role, role), (words.field, _text(field, "name", lang))),
        items_heading=words.paths,
        items=tuple(
            Item(f"/roadmaps/{p.slug}", _text(p, "title", lang), _text(p, "summary", lang))
            for p in owned
        ),
        job_title=role,
    )


def _course(session: Session, route: Route) -> Outcome:
    """A published course with its lesson count and trainer."""
    lang, words = route.lang, WORDS[route.lang]
    lessons = select(func.count(Lesson.id)).where(Lesson.course_id == Course.id).scalar_subquery()
    row = session.execute(
        select(Course, Trainer, lessons)
        .join(Trainer, Trainer.id == Course.trainer_id)
        .where(Course.slug == route.slug)
    ).one_or_none()
    if row is None:
        return 404
    course, trainer, lesson_count = row
    if course.status != "published":
        return 410
    title = _text(course, "title", lang)
    return PageContent(
        title=title,
        heading=title,
        summary=_text(course, "summary", lang),
        paragraphs=(_text(course, "about", lang),),
        crumbs=(_section(words, "courses"), Item(route.path, title)),
        facts=((words.lessons, str(lesson_count)),),
        owner=_owner_item(trainer, lang),
        owner_label=words.trainer,
    )


def _live_session(session: Session, route: Route) -> Outcome:
    """A live session of a public path: title, date and trainer (never the join link)."""
    lang, words = route.lang, WORDS[route.lang]
    row = session.execute(
        select(LiveSession, Trainer)
        .join(Path, Path.id == LiveSession.path_id)
        .join(Trainer, Trainer.id == LiveSession.trainer_id)
        .where(LiveSession.slug == route.slug, Path.status.in_(PUBLIC_PATH_STATUSES))
    ).one_or_none()
    if row is None:
        return 404
    live, trainer = row
    title = _text(live, "title", lang)
    when = _when(live.starts_at)
    return PageContent(
        title=title,
        heading=title,
        summary=_text(live, "description", lang) or f"{when} · {_text(trainer, 'name', lang)}",
        crumbs=(_section(words, "live"), Item(route.path, title)),
        facts=((words.starts, when),),
        owner=_owner_item(trainer, lang),
        owner_label=words.trainer,
    )
