"""The design's six sample courses (P04, P05) as plain data for `seed.py`."""

from dataclasses import dataclass

# One stable public sample embed on the privacy-friendly YouTube domain; no media is stored here.
SAMPLE_VIDEO_URL = "https://www.youtube-nocookie.com/embed/M7lc1UVf-VE"

ALL_LEVELS = ("essentials", "practitioner", "mastery")


@dataclass(frozen=True)
class SampleLesson:
    """One lesson: Arabic and English title, and its length in seconds."""

    title_ar: str
    title_en: str
    seconds: int


@dataclass(frozen=True)
class SampleCourse:
    """One sample course with its lessons and the topic levels it feeds."""

    slug: str
    title_ar: str
    title_en: str
    summary_ar: str
    summary_en: str
    about_ar: str
    about_en: str
    trainer_slug: str
    cover_kind: str
    topic: tuple[str, str]  # (path slug, topic slug)
    levels: tuple[str, ...]
    lessons: tuple[SampleLesson, ...]


def _mmss(text: str) -> int:
    minutes, seconds = text.split(":")
    return int(minutes) * 60 + int(seconds)


def _even(total_minutes: int, titles: tuple[tuple[str, str], ...]) -> tuple[SampleLesson, ...]:
    """Lessons that share `total_minutes` equally; the last takes the remainder seconds."""
    total = total_minutes * 60
    each = total // len(titles)
    lessons = [SampleLesson(ar, en, each) for ar, en in titles]
    lessons[-1] = SampleLesson(titles[-1][0], titles[-1][1], total - each * (len(titles) - 1))
    return tuple(lessons)


JAVASCRIPT_LESSONS = tuple(
    SampleLesson(ar, en, _mmss(length))
    for ar, en, length in (
        ("ما هي JavaScript؟", "What is JavaScript?", "8:20"),
        ("المتغيّرات والأنواع", "Variables and types", "24:10"),
        ("الشروط", "Conditions", "18:45"),
        ("الحلقات", "Loops", "21:30"),
        ("الدوال", "Functions", "27:05"),
        ("المصفوفات", "Arrays", "25:40"),
        ("الكائنات", "Objects", "22:15"),
        ("ما هو DOM؟", "What is the DOM?", "19:50"),
        ("الأحداث والنقرات", "Events and clicks", "23:35"),
        ("مشروع: قائمة المهام (1)", "Project: to-do list (1)", "34:00"),
        ("مشروع: قائمة المهام (2)", "Project: to-do list (2)", "38:20"),
        ("الحفظ في المتصفّح", "Saving in the browser", "20:10"),
    )
)

SAMPLE_COURSES = (
    SampleCourse(
        "javascript-from-scratch",
        "JavaScript من الصفر",
        "JavaScript from Scratch",
        "من المتغيّرات إلى أول تطبيق تفاعلي.",
        "From variables to your first interactive app.",
        "دورة عملية تبدأ من أول سطر JavaScript وتنتهي بتطبيق مهام تبنيه بنفسك."
        " مناسبة لمن أنهى أساسيات HTML و CSS.",
        "A hands-on course from your first line of JavaScript to a to-do app you build yourself."
        " Right for anyone who has finished the HTML and CSS basics.",
        "layla-haddad",
        "js",
        ("web-development", "javascript"),
        ("essentials", "mastery"),
        JAVASCRIPT_LESSONS,
    ),
    SampleCourse(
        "git-and-github",
        "Git و GitHub عملياً",
        "Git and GitHub in Practice",
        "احفظ عملك وشاركه كما يفعل المحترفون.",
        "Save your work and share it the way professionals do.",
        "تتعلّم الالتزامات والفروع والمراجعة عبر GitHub بتمارين على مشروع حقيقي.",
        "Learn commits, branches and review on GitHub with exercises on a real project.",
        "yousef-al-ali",
        "git",
        ("web-development", "git"),
        ("essentials", "practitioner"),
        _even(
            150,
            (
                ("لماذا نحتاج إلى Git؟", "Why we need Git"),
                ("أول مستودع والتزام", "Your first repository and commit"),
                ("الفروع والدمج", "Branches and merging"),
                ("العمل مع GitHub", "Working with GitHub"),
                ("طلبات الدمج والمراجعة", "Pull requests and review"),
                ("حل التعارضات", "Resolving conflicts"),
            ),
        ),
    ),
    SampleCourse(
        "react-for-beginners",
        "React للمبتدئين",
        "React for Beginners",
        "المكوّنات والحالة وبناء أول واجهة.",
        "Components, state and building your first interface.",
        "تبني واجهة كاملة خطوة بخطوة: مكوّنات، حالة، أحداث ونماذج.",
        "Build a full interface step by step: components, state, events and forms.",
        "layla-haddad",
        "react",
        ("web-development", "react"),
        ("essentials", "practitioner"),
        _even(
            540,
            (
                ("لماذا React؟", "Why React?"),
                ("أول مكوّن", "Your first component"),
                ("JSX", "JSX"),
                ("الخصائص", "Props"),
                ("الحالة", "State"),
                ("الأحداث", "Events"),
                ("القوائم والمفاتيح", "Lists and keys"),
                ("النماذج", "Forms"),
                ("التأثيرات الجانبية", "Effects"),
                ("جلب البيانات", "Fetching data"),
                ("مشاركة الحالة", "Sharing state"),
                ("التوجيه", "Routing"),
                ("مشروع: تطبيق صغير", "Project: a small app"),
                ("النشر", "Publishing"),
            ),
        ),
    ),
    SampleCourse(
        "nodejs-and-apis",
        "Node.js وبناء API",
        "Node.js and Building an API",
        "أول خادم لك، ثم واجهة برمجية كاملة.",
        "Your first server, then a complete API.",
        "من تشغيل أول خادم إلى واجهة برمجية بمسارات وتحقق من المدخلات وقاعدة بيانات.",
        "From running your first server to an API with routes, input validation and a database.",
        "omar-al-khatib",
        "node",
        ("web-development", "node"),
        ("essentials", "practitioner"),
        _even(
            420,
            (
                ("ما هو Node.js؟", "What is Node.js?"),
                ("الوحدات و npm", "Modules and npm"),
                ("أول خادم", "Your first server"),
                ("المسارات", "Routing"),
                ("الوسطاء", "Middleware"),
                ("التحقق من المدخلات", "Input validation"),
                ("قاعدة البيانات", "The database"),
                ("إنشاء وقراءة", "Create and read"),
                ("تعديل وحذف", "Update and delete"),
                ("المصادقة", "Authentication"),
                ("الاختبار والنشر", "Testing and deploying"),
            ),
        ),
    ),
    SampleCourse(
        "sql-for-data-analysis",
        "SQL لتحليل البيانات",
        "SQL for Data Analysis",
        "استعلم عن البيانات واربط الجداول بثقة.",
        "Query data and join tables with confidence.",
        "تتعلّم كتابة الاستعلامات والتجميع والربط لتجيب عن أسئلة حقيقية من البيانات.",
        "Learn to write queries, group and join to answer real questions from data.",
        "sara-mansour",
        "sql",
        ("data-analysis", "sql"),
        ("essentials", "practitioner"),
        _even(
            300,
            (
                ("الجداول والصفوف", "Tables and rows"),
                ("SELECT و WHERE", "SELECT and WHERE"),
                ("الترتيب والحدود", "Sorting and limits"),
                ("الدوال التجميعية", "Aggregate functions"),
                ("GROUP BY", "GROUP BY"),
                ("ربط الجداول", "Joining tables"),
                ("الربط الخارجي", "Outer joins"),
                ("الاستعلامات الفرعية", "Subqueries"),
                ("التواريخ والنصوص", "Dates and text"),
                ("مشروع تحليل", "Analysis project"),
            ),
        ),
    ),
    SampleCourse(
        "python-for-data",
        "Python للبيانات",
        "Python for Data",
        "pandas والتنظيف والتحليل الأول.",
        "pandas, cleaning and your first analysis.",
        "تستخدم Python و pandas لتنظيف البيانات واستكشافها وإخراج أول تحليل.",
        "Use Python and pandas to clean and explore data and produce your first analysis.",
        "reem-al-zoubi",
        "python",
        ("data-analysis", "python"),
        ("essentials", "practitioner"),
        _even(
            360,
            (
                ("إعداد البيئة", "Setting up"),
                ("أساسيات Python", "Python basics"),
                ("مقدمة إلى pandas", "Introducing pandas"),
                ("قراءة الملفات", "Reading files"),
                ("تنظيف البيانات", "Cleaning data"),
                ("التصفية والتجميع", "Filtering and grouping"),
                ("الرسوم البيانية", "Charts"),
                ("دمج الجداول", "Merging tables"),
                ("مشروع تحليل", "Analysis project"),
            ),
        ),
    ),
)

# Trainers the courses need that item 4 does not seed: (slug, name_ar, name_en, portrait).
EXTRA_TRAINERS = (
    ("yousef-al-ali", "يوسف العلي", "Yousef Al-Ali", "p03"),
    ("omar-al-khatib", "عمر الخطيب", "Omar Al-Khatib", "p04"),
    ("reem-al-zoubi", "ريم الزعبي", "Reem Al-Zoubi", "p05"),
)
