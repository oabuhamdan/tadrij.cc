"""The few fixed words of the HTML summary (headings, labels, error pages), in both languages.

The app's own strings live in the frontend; these are the server-rendered counterparts, kept
short on purpose (the app replaces the summary as soon as it starts).
"""

from dataclasses import dataclass

from app.seo.brand import Lang


@dataclass(frozen=True)
class Words:
    """Labels and error copy in one language."""

    home: str
    roadmaps: str
    trainers: str
    courses: str
    live: str
    topics: str
    owner: str
    role: str
    field: str
    paths: str
    lessons: str
    trainer: str
    starts: str
    explore: str
    not_found_title: str
    not_found_text: str
    gone_title: str
    gone_text: str
    breadcrumb: str
    depths: tuple[str, str, str]  # Essentials, Practitioner, Mastery
    hours: str  # "{depth} - {n} hours" (format with depth and n)
    community: str  # "From the community - {depth}"
    kinds: dict[str, str]  # resource kinds


WORDS: dict[Lang, Words] = {
    "ar": Words(
        home="الرئيسية",
        roadmaps="المسارات",
        trainers="المدرّبون",
        courses="الدورات",
        live="التدريب المباشر",
        topics="المحطات",
        owner="مسؤول المسار",
        role="الدور",
        field="المجال",
        paths="المسارات",
        lessons="عدد الدروس",
        trainer="المدرّب",
        starts="الموعد",
        explore="تصفّح",
        not_found_title="الصفحة غير موجودة",
        not_found_text="لم نجد هذه الصفحة. ربما تغيّر العنوان.",
        gone_title="الصفحة غير متاحة",
        gone_text="هذه الصفحة لم تعد متاحة للعامة.",
        breadcrumb="مسار التنقل",
        depths=("الأساسيات", "الممارس", "الإتقان"),
        hours="{depth} - {n} ساعة",
        community="من المجتمع - {depth}",
        kinds={"video": "فيديو", "article": "مقال", "book": "كتاب", "project": "مشروع"},
    ),
    "en": Words(
        home="Home",
        roadmaps="Roadmaps",
        trainers="Trainers",
        courses="Courses",
        live="Live training",
        topics="Topics",
        owner="Path owner",
        role="Role",
        field="Field",
        paths="Paths",
        lessons="Lessons",
        trainer="Trainer",
        starts="Starts",
        explore="Explore",
        not_found_title="Page not found",
        not_found_text="We could not find this page. The address may have changed.",
        gone_title="Page unavailable",
        gone_text="This page is no longer available to the public.",
        breadcrumb="Breadcrumb",
        depths=("Essentials", "Practitioner", "Mastery"),
        hours="{depth} - {n} hours",
        community="From the community - {depth}",
        kinds={"video": "Video", "article": "Article", "book": "Book", "project": "Project"},
    ),
}
