"""Sample levels and resources of the seeded paths (design RoadmapMap `RAW` and `DET`).

`javascript` and `git` carry the prototype's detailed data; every other topic gets its
generated placeholder levels. The prototype's live-session resources are left out (item 11).
Urls are stable public documentation pages.
"""

from dataclasses import dataclass, field

Pair = tuple[str, str]  # (Arabic, English)


@dataclass(frozen=True)
class ResourceSample:
    """One resource: kind, title, optional meta, url and the expandable details."""

    kind: str
    title: Pair
    url: str | None = None
    meta: Pair | None = None
    about: Pair | None = None
    steps: tuple[Pair, ...] = ()
    links: tuple[tuple[Pair, str], ...] = ()
    done_when: Pair | None = None
    tip: Pair | None = None
    language: str = "ar"  # `en` marks material that exists only in English


@dataclass(frozen=True)
class LevelSample:
    """One depth of a topic."""

    summary: Pair
    hours: int
    outcomes: tuple[Pair, ...]
    checklist: tuple[Pair, ...]
    resources: tuple[ResourceSample, ...] = field(default=())


MDN_JS = "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Scripting"
MDN_FETCH = "https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch"

JAVASCRIPT = (
    LevelSample(
        (
            "الحد الأدنى: شاهد الدورة المكثّفة وابنِ تطبيقاً صغيراً.",
            "Minimum: watch the crash course and build a small app.",
        ),
        4,
        (
            (
                "تكتب متغيّرات ودوال وحلقات بثقة",
                "You write variables, functions and loops with confidence",
            ),
            ("تبني تطبيق مهام بسيطاً", "You build a simple todo app"),
        ),
        (("شاهد الدورة", "Watch the course"), ("ابنِ تطبيقاً صغيراً", "Build a small app")),
        (
            ResourceSample(
                "video",
                ("JavaScript في ساعتين", "JavaScript in two hours"),
                MDN_JS,
                ("1:52:00 · ليلى حدّاد", "1:52:00 · Layla Haddad"),
                (
                    "دورة مكثّفة تغطي المتغيّرات والدوال والحلقات "
                    "والتعامل مع الصفحة. تكفي لتبدأ البناء.",
                    "A crash course on variables, functions, loops and working with the page. "
                    "Enough to start building.",
                ),
                (
                    (
                        "شاهد الأقسام 1 إلى 4 وطبّق مع الفيديو.",
                        "Watch sections 1 to 4 and code along.",
                    ),
                    (
                        "حلّ التمارين في نهاية كل قسم.",
                        "Solve the exercises at the end of each section.",
                    ),
                    ("شاهد القسم 5 عن DOM.", "Watch section 5 on the DOM."),
                ),
                (
                    (("الفيديو", "The video"), MDN_JS),
                    (
                        ("ملفات الدورة على GitHub", "Course files on GitHub"),
                        "https://github.com/mdn/learning-area",
                    ),
                ),
                (
                    "أنهيت الفيديو وحللت تمارين الأقسام الخمسة.",
                    "You finished the video and solved the exercises of all five sections.",
                ),
                (
                    "إن كانت السرعة عالية، شغّله بسرعة 0.75.",
                    "If it is too fast, play it at 0.75 speed.",
                ),
                language="en",
            ),
            ResourceSample(
                "project",
                ("تطبيق قائمة مهام", "Todo app"),
                None,
                ("أضف المهام وأنجزها واحذفها", "Add tasks, finish them and delete them"),
                (
                    "مشروع صغير تنجزه وحدك لتثبّت ما تعلّمته: إضافة مهام وإنجازها وحذفها.",
                    "A small project you do alone to lock in what you learned: "
                    "add, finish and delete tasks.",
                ),
                (
                    ("ابنِ صفحة فيها حقل وزر.", "Build a page with a field and a button."),
                    ("أضف المهام إلى قائمة.", "Add the tasks to a list."),
                    (
                        "اجعل المهمة تُشطب عند الضغط عليها.",
                        "Strike a task through when it is clicked.",
                    ),
                    ("ارفع الكود على GitHub.", "Push the code to GitHub."),
                ),
                (
                    (("وصف المشروع", "Project brief"), "https://github.com/topics/todo-app"),
                    (("مثال للواجهة", "Interface example"), "https://todomvc.com/"),
                ),
                (
                    "التطبيق يعمل، والكود مرفوع على GitHub برابط عام.",
                    "The app works and the code is on GitHub at a public link.",
                ),
            ),
        ),
    ),
    LevelSample(
        (
            "معرفة عملية: دورة كاملة ومشروع يستخدم API.",
            "Working knowledge: a full course and a project that uses an API.",
        ),
        25,
        (
            ("تكتب كوداً غير متزامن", "You write asynchronous code"),
            ("تجلب بيانات من API وتعرضها", "You fetch data from an API and show it"),
        ),
        (
            ("أكمل الدورة", "Finish the course"),
            ("ابنِ مشروعاً يستخدم API", "Build a project that uses an API"),
        ),
        (
            ResourceSample(
                "video",
                ("JavaScript من الصفر (دورة كاملة)", "JavaScript from scratch (full course)"),
                MDN_JS,
                ("12 درساً · 6 س · ليلى حدّاد", "12 lessons · 6 h · Layla Haddad"),
                (
                    "شاهد الفيديو بالترتيب، وطبّق الأمثلة بنفسك أثناء المشاهدة.",
                    "Watch the video in order and try the examples yourself as you watch.",
                ),
                (
                    ("شاهد الفيديو كاملاً.", "Watch the whole video."),
                    ("أعد كتابة الأمثلة في محرّرك.", "Rewrite the examples in your editor."),
                ),
                (),
                ("أنهيت الفيديو وطبّقت أمثلته.", "You finished the video and applied its examples."),
                language="en",
            ),
            ResourceSample(
                "article",
                ("شرح fetch و async/await", "fetch and async/await explained"),
                MDN_FETCH,
                ("MDN Web Docs · 12 د", "MDN Web Docs · 12 min"),
                (
                    "اقرأ المقال وجرّب الأمثلة في المتصفّح.",
                    "Read the article and try the examples in the browser.",
                ),
                (
                    ("اقرأ المقال.", "Read the article."),
                    ("جرّب كل مثال بنفسك.", "Try every example yourself."),
                ),
                (),
                ("تستطيع شرح الفكرة بكلماتك.", "You can explain the idea in your own words."),
                language="en",
            ),
            ResourceSample(
                "project",
                ("تطبيق طقس", "Weather app"),
                None,
                ("يجلب الطقس من API عام", "Fetches the weather from a public API"),
                (
                    "مشروع تنجزه وحدك، ثم ترفعه برابط عام.",
                    "A project you do alone, then publish at a public link.",
                ),
                (
                    ("اقرأ المطلوب.", "Read the brief."),
                    ("ابنِ المشروع.", "Build the project."),
                    ("ارفعه على GitHub.", "Push it to GitHub."),
                ),
                (),
                (
                    "المشروع يعمل ومرفوع برابط عام.",
                    "The project works and is online at a public link.",
                ),
            ),
        ),
    ),
    LevelSample(
        (
            "إتقان: كتاب معمّق ومشروع أكبر يراجعه مدرّب.",
            "Mastery: a deep book and a bigger project a trainer reviews.",
        ),
        60,
        (
            ("تفهم النطاقات والإغلاقات", "You understand scopes and closures"),
            ("تبني تطبيقاً قابلاً للصيانة", "You build a maintainable app"),
        ),
        (("اقرأ الكتاب", "Read the book"), ("احصل على مراجعة المدرّب", "Get the trainer's review")),
        (
            ResourceSample(
                "book",
                ("You Don't Know JS Yet", "You Don't Know JS Yet"),
                "https://github.com/getify/You-Dont-Know-JS",
                ("Kyle Simpson · مجاني · ≈ 20 س", "Kyle Simpson · free · ≈ 20 h"),
                (
                    "قراءة معمّقة لمن يريد الفهم الكامل.",
                    "A deep read for those who want full understanding.",
                ),
                (
                    ("اقرأ الفصول المحدّدة.", "Read the chosen chapters."),
                    ("دوّن ملاحظاتك.", "Take notes."),
                ),
                (),
                (
                    "أنهيت الفصول وحللت تمارينها.",
                    "You finished the chapters and solved their exercises.",
                ),
            ),
            ResourceSample(
                "project",
                ("لوحة مهام كاملة", "Full dashboard"),
                None,
                ("يراجعها مدرّب", "Reviewed by a trainer"),
                (
                    "مشروع تنجزه وحدك، ثم ترفعه برابط عام.",
                    "A project you do alone, then publish at a public link.",
                ),
                (
                    ("اقرأ المطلوب.", "Read the brief."),
                    ("ابنِ المشروع.", "Build the project."),
                    ("ارفعه على GitHub.", "Push it to GitHub."),
                ),
                (),
                (
                    "المشروع يعمل ومرفوع برابط عام.",
                    "The project works and is online at a public link.",
                ),
            ),
        ),
    ),
)

GIT = (
    LevelSample(
        (
            "الحد الأدنى: افهم الإيداعات والفروع، وارفع مشروعاً إلى GitHub.",
            "Minimum: understand commits and branches, and push a project to GitHub.",
        ),
        3,
        (
            ("تحفظ تغييراتك بإيداعات واضحة", "You save your changes in clear commits"),
            ("تشارك مشروعك برابط", "You share your project with a link"),
        ),
        (
            ("شاهد فيديو المقدّمة", "Watch the introduction video"),
            ("ارفع مشروعاً إلى GitHub", "Push a project to GitHub"),
        ),
        (
            ResourceSample(
                "video",
                ("Git و GitHub للمبتدئين", "Git and GitHub for beginners"),
                "https://docs.github.com/en/get-started/start-your-journey",
                ("55 د · يوسف العلي", "55 min · Yousef Al-Ali"),
                (
                    "شاهد الفيديو بالترتيب، وطبّق الأمثلة بنفسك أثناء المشاهدة.",
                    "Watch the video in order and try the examples yourself as you watch.",
                ),
                (
                    ("شاهد الفيديو كاملاً.", "Watch the whole video."),
                    ("أعد كتابة الأمثلة في محرّرك.", "Rewrite the examples in your editor."),
                ),
                (),
                ("أنهيت الفيديو وطبّقت أمثلته.", "You finished the video and applied its examples."),
            ),
            ResourceSample(
                "project",
                ("ارفع تطبيق المهام", "Push the todo app"),
                None,
                ("مستودع عام مع README", "A public repository with a README"),
                (
                    "مشروع تنجزه وحدك، ثم ترفعه برابط عام.",
                    "A project you do alone, then publish at a public link.",
                ),
                (
                    ("اقرأ المطلوب.", "Read the brief."),
                    ("ابنِ المشروع.", "Build the project."),
                    ("ارفعه على GitHub.", "Push it to GitHub."),
                ),
                (),
                (
                    "المشروع يعمل ومرفوع برابط عام.",
                    "The project works and is online at a public link.",
                ),
            ),
        ),
    ),
)

# Levels each seeded topic has, as the prototype's `avail`: (path, topic) -> count.
LEVEL_COUNTS: dict[tuple[str, str], int] = {
    ("web-development", "html"): 3,
    ("web-development", "javascript"): 3,
    ("web-development", "git"): 1,
    ("web-development", "react"): 2,
    ("web-development", "projects"): 3,
    ("web-development", "deployment"): 1,
    ("web-development", "node"): 2,
    ("web-development", "databases"): 2,
    ("web-development", "apis"): 1,
    ("data-analysis", "excel"): 3,
    ("data-analysis", "sql"): 3,
    ("data-analysis", "python"): 2,
    ("data-analysis", "power-bi"): 2,
    ("data-analysis", "statistics"): 2,
}

DETAILED = {("web-development", "javascript"): JAVASCRIPT, ("web-development", "git"): GIT}

# Documentation page opened by a placeholder topic's video.
TOPIC_DOCS: dict[str, str] = {
    "html": "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content",
    "react": "https://react.dev/learn",
    "projects": "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Scripting",
    "deployment": "https://docs.github.com/en/pages",
    "node": "https://nodejs.org/en/learn",
    "databases": "https://www.postgresql.org/docs/current/tutorial.html",
    "apis": "https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API",
    "excel": "https://support.microsoft.com/en-us/excel",
    "sql": "https://www.postgresql.org/docs/current/tutorial-sql.html",
    "python": "https://docs.python.org/3/tutorial/",
    "power-bi": "https://learn.microsoft.com/en-us/power-bi/",
    "statistics": "https://docs.python.org/3/library/statistics.html",
}

PLACEHOLDER_HOURS = (5, 20, 40)
PLACEHOLDER_SUMMARY = (
    ("الحد الأدنى", "Minimum"),
    ("معرفة عملية", "Working knowledge"),
    ("إتقان", "Mastery"),
)


def placeholder_levels(topic_slug: str, title: Pair, count: int) -> tuple[LevelSample, ...]:
    """The prototype's generated levels for a topic without detailed data (design `RAW`)."""
    levels = []
    for index in range(count):
        label_ar, label_en = PLACEHOLDER_SUMMARY[index]
        minutes = (index + 1) * 90
        levels.append(
            LevelSample(
                (
                    f"{label_ar}: دورة مختارة وتمرين تطبيقي.",
                    f"{label_en}: a chosen course and a practice exercise.",
                ),
                PLACEHOLDER_HOURS[index],
                (
                    ("تفهم المفاهيم الأساسية", "You understand the core ideas"),
                    ("تطبّقها في مشروع صغير", "You apply them in a small project"),
                ),
                (("شاهد الدورة", "Watch the course"), ("أكمل التمرين", "Finish the exercise")),
                (
                    ResourceSample(
                        "video",
                        (f"مقدّمة إلى {title[0]}", f"Introduction to {title[1]}"),
                        TOPIC_DOCS[topic_slug],
                        (f"{minutes} د", f"{minutes} min"),
                        (
                            "شاهد الفيديو بالترتيب، وطبّق الأمثلة بنفسك أثناء المشاهدة.",
                            "Watch the video in order and try the examples yourself as you watch.",
                        ),
                        (
                            ("شاهد الفيديو كاملاً.", "Watch the whole video."),
                            ("أعد كتابة الأمثلة في محرّرك.", "Rewrite the examples in your editor."),
                        ),
                        (),
                        (
                            "أنهيت الفيديو وطبّقت أمثلته.",
                            "You finished the video and applied its examples.",
                        ),
                    ),
                    ResourceSample(
                        "project",
                        (f"تمرين: {title[0]}", f"Exercise: {title[1]}"),
                        None,
                        ("تمرين قصير تطبيقي", "A short practice exercise"),
                        (
                            "مشروع تنجزه وحدك، ثم ترفعه برابط عام.",
                            "A project you do alone, then publish at a public link.",
                        ),
                        (
                            ("اقرأ المطلوب.", "Read the brief."),
                            ("ابنِ المشروع.", "Build the project."),
                        ),
                        (),
                        (
                            "المشروع يعمل ومرفوع برابط عام.",
                            "The project works and is online at a public link.",
                        ),
                    ),
                ),
            )
        )
    return tuple(levels)
