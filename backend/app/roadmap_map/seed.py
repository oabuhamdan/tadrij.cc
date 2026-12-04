"""Seed the map data of the sample paths: header facts, links, fork, milestone and positions.

Map positions are design coordinates from the reading start edge (`map_x = 900 - x` of the
prototype's Arabic layout); source: design RoadmapMap sample data.
"""

from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.fields import sample_hvac
from app.roadmap_map.level_seed import seed_levels
from app.roadmap_map.models import PathLink, PathProfile, TopicLink, TopicProfile
from app.roadmaps.models import Path, Topic

DEPENDS_ON = ("roadmaps",)
SPECIAL_STEP_POSITION = 20  # a fork or milestone sits on the step it closes, in the last slot


@dataclass(frozen=True)
class Node:
    """A node's map position, description (ar, en), the nodes it comes after and, for a fork
    or milestone, the topic row to create: (kind, title ar, title en, step)."""

    slug: str
    x: int
    y: int
    description: tuple[str, str]
    after: tuple[str, ...] = ()
    special: tuple[str, str, str, int] | None = None


@dataclass(frozen=True)
class Link:
    """One community link: kind, label (ar, en) and https url."""

    kind: str
    label: tuple[str, str]
    url: str


@dataclass(frozen=True)
class MapSeed:
    """Everything the map adds to one sample path."""

    last_reviewed_on: date
    links: tuple[Link, ...]
    nodes: tuple[Node, ...] = field(default=())


WEB = MapSeed(
    date(2026, 9, 28),
    (
        Link(
            "discord",
            ("انضم لمجتمع تطوير الويب", "Join the Web Development community"),
            "https://discord.gg/tadrij-web",
        ),
        Link(
            "telegram",
            ("قناة إعلانات المسار", "Path announcements channel"),
            "https://t.me/tadrij_web",
        ),
        Link(
            "github",
            ("أمثلة المسار على GitHub", "Path examples on GitHub"),
            "https://github.com/tadrij/web-path",
        ),
    ),
    (
        Node(
            "html",
            110,
            90,
            (
                "بنية الصفحة وتنسيقها: العناوين والروابط والنماذج والتخطيط.",
                "How a page is built and styled: headings, links, forms and layout.",
            ),
        ),
        Node(
            "javascript",
            310,
            90,
            (
                "لغة التفاعل في الويب: المتغيّرات والدوال، والتعامل مع الصفحة.",
                "The language of web interaction: variables, functions and working with the page.",
            ),
            ("html",),
        ),
        Node(
            "git",
            510,
            90,
            (
                "احفظ تاريخ عملك، تعاون مع الآخرين، واعرض مشاريعك.",
                "Keep the history of your work, collaborate with others and show your projects.",
            ),
            ("javascript",),
        ),
        Node(
            "fork",
            730,
            345,
            (
                "هنا ينقسم الطريق. اختر الفرع الأقرب لما تحبّ أن تبنيه.",
                "The road splits here. Choose the branch closest to what you want to build.",
            ),
            ("git",),
            ("fork", "اختر اتجاهك", "Choose your direction", 3),
        ),
        Node(
            "react",
            540,
            250,
            (
                "ابنِ واجهات من مكوّنات قابلة لإعادة الاستخدام.",
                "Build interfaces from reusable components.",
            ),
            ("fork",),
        ),
        Node(
            "projects",
            380,
            250,
            (
                "حوّل ما تعلّمته إلى مشاريع لمعرض أعمالك.",
                "Turn what you learned into projects for your portfolio.",
            ),
            ("react",),
        ),
        Node(
            "deployment",
            220,
            250,
            (
                "انشر مشروعك على الإنترنت برابط تشاركه.",
                "Put your project online with a link you can share.",
            ),
            ("projects",),
        ),
        Node(
            "node",
            540,
            440,
            (
                "شغّل JavaScript على الخادم وابنِ أول خدمة ويب.",
                "Run JavaScript on the server and build your first web service.",
            ),
            ("fork",),
        ),
        Node(
            "databases",
            380,
            440,
            (
                "خزّن البيانات واسترجعها: SQL والجداول والعلاقات.",
                "Store and fetch data: SQL, tables and relations.",
            ),
            ("node",),
        ),
        Node(
            "apis",
            220,
            440,
            (
                "صمّم واجهات برمجية واضحة يستخدمها الآخرون.",
                "Design clear programming interfaces that others use.",
            ),
            ("databases",),
        ),
        Node(
            "milestone",
            90,
            345,
            ("محطة نهاية المرحلة الأولى.", "The end of the first stage."),
            ("deployment", "apis"),
            ("milestone", "جاهز لوظائف الويب للمبتدئين", "Ready for entry-level web jobs", 6),
        ),
    ),
)

DATA = MapSeed(
    date(2026, 10, 5),
    (
        Link(
            "github",
            ("أمثلة المسار على GitHub", "Path examples on GitHub"),
            "https://github.com/tadrij/data-path",
        ),
    ),
    (
        Node(
            "excel",
            110,
            90,
            (
                "جداول البيانات والصيغ والجداول المحورية.",
                "Spreadsheets, formulas and pivot tables.",
            ),
        ),
        Node(
            "sql",
            310,
            90,
            ("اسأل قواعد البيانات أسئلة بلغة SQL.", "Ask databases questions in SQL."),
            ("excel",),
        ),
        Node(
            "python",
            510,
            90,
            ("حلّل البيانات ببرمجة Python.", "Analyse data by programming in Python."),
            ("sql",),
        ),
        Node(
            "fork",
            730,
            345,
            (
                "هنا ينقسم الطريق. اختر الفرع الأقرب لما تحبّ أن تبنيه.",
                "The road splits here. Choose the branch closest to what you want to build.",
            ),
            ("python",),
            ("fork", "اختر اتجاهك", "Choose your direction", 3),
        ),
        Node(
            "power-bi",
            540,
            250,
            ("حوّل الأرقام إلى لوحات مرئية.", "Turn numbers into visual dashboards."),
            ("fork",),
        ),
        Node(
            "statistics",
            540,
            440,
            ("افهم ما تقوله البيانات فعلاً.", "Understand what the data really says."),
            ("fork",),
        ),
        Node(
            "milestone",
            360,
            345,
            ("محطة نهاية المرحلة الأولى.", "The end of the first stage."),
            ("power-bi", "statistics"),
            (
                "milestone",
                "جاهز لوظائف تحليل البيانات للمبتدئين",
                "Ready for entry-level data jobs",
                4,
            ),
        ),
    ),
)

HVAC = MapSeed(
    date(*sample_hvac.LAST_REVIEWED),
    (),
    tuple(Node(*node) for node in sample_hvac.NODES),
)

MAPS = {"web-development": WEB, "data-analysis": DATA, sample_hvac.PATH_SLUG: HVAC}


def seed(session: Session) -> None:
    """Upsert the header facts, links, special nodes, positions, trails and levels; idempotent."""
    for slug, sample in MAPS.items():
        path = session.scalars(select(Path).where(Path.slug == slug)).one()
        _upsert_profile(session, path.id, sample.last_reviewed_on)
        _sync_links(session, path.id, sample.links)
        topic_ids = _upsert_nodes(session, path.id, sample.nodes)
        _sync_trails(session, topic_ids, sample.nodes)
    session.flush()
    seed_levels(session)


def _upsert_profile(session: Session, path_id: int, reviewed: date) -> None:
    """Set the path's last review date."""
    profile = session.get(PathProfile, path_id) or PathProfile(path_id=path_id)
    profile.last_reviewed_on = reviewed
    session.add(profile)


def _sync_links(session: Session, path_id: int, links: tuple[Link, ...]) -> None:
    """Replace the path's links with the sample's, in order."""
    session.execute(delete(PathLink).where(PathLink.path_id == path_id))
    session.flush()
    for position, link in enumerate(links, start=1):
        session.add(
            PathLink(
                path_id=path_id,
                position=position,
                kind=link.kind,
                label_ar=link.label[0],
                label_en=link.label[1],
                url=link.url,
            )
        )


def _upsert_nodes(session: Session, path_id: int, nodes: tuple[Node, ...]) -> dict[str, int]:
    """Create fork and milestone rows, then positions and descriptions; returns slug -> id."""
    ids: dict[str, int] = {}
    for node in nodes:
        topic = session.scalar(
            select(Topic).where(Topic.path_id == path_id, Topic.slug == node.slug)
        )
        if node.special is not None:
            kind, title_ar, title_en, step = node.special
            topic = topic or Topic(path_id=path_id, slug=node.slug)
            topic.kind, topic.step, topic.step_position = kind, step, SPECIAL_STEP_POSITION
            topic.title_ar = topic.short_title_ar = title_ar
            topic.title_en = topic.short_title_en = title_en
            session.add(topic)
            session.flush()
        if topic is None:
            raise LookupError(f"topic {node.slug} of the sample map is missing")
        ids[node.slug] = topic.id
        profile = session.get(TopicProfile, topic.id) or TopicProfile(topic_id=topic.id)
        profile.map_x, profile.map_y = node.x, node.y
        profile.description_ar, profile.description_en = node.description
        session.add(profile)
    return ids


def _sync_trails(session: Session, ids: dict[str, int], nodes: tuple[Node, ...]) -> None:
    """Make the stored 'comes after' links of these nodes exactly the sample's."""
    wanted = {(ids[n.slug], ids[a]) for n in nodes for a in n.after}
    rows = session.execute(
        select(TopicLink.topic_id, TopicLink.after_topic_id).where(
            TopicLink.topic_id.in_(ids.values())
        )
    )
    stored = {(topic_id, after_id) for topic_id, after_id in rows}
    for topic_id, after_id in stored - wanted:
        session.execute(
            delete(TopicLink).where(
                TopicLink.topic_id == topic_id, TopicLink.after_topic_id == after_id
            )
        )
    for topic_id, after_id in wanted - stored:
        session.add(TopicLink(topic_id=topic_id, after_topic_id=after_id))
