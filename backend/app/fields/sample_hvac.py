"""The non-tech sample of the "Any field" Decision: an HVAC path in mechanical engineering.

Plain tuples only, so the trainers, roadmaps and roadmap_map seeds can build their own sample
types from them without importing each other. Each tuple lists its values in the order of the
constructor of the seed type named beside it.
"""

from app.roadmap_map.level_samples import LevelSample, Pair, ResourceSample

PATH_SLUG = "hvac-basics"
TRAINER_SLUG = "rami-zayed"

# trainers.seed.SampleTrainer(slug, names, portrait, roles, field, tags, years)
TRAINER: tuple[str, str, str, str, str, str, str, tuple[Pair, ...], int] = (
    TRAINER_SLUG,
    "رامي زايد",
    "Rami Zayed",
    "p04",
    "مهندس تكييف وتبريد",
    "HVAC engineer",
    "mechanical-engineering",
    (("التكييف", "Air conditioning"), ("التبريد", "Refrigeration")),
    11,
)

# roadmaps.seed.SamplePath(slug, title ar/en, summary ar/en, status, audience, cover, field,
# owner, hours, display_order)
PATH: tuple[str, str, str, str, str, str, str, str, str, str, tuple[int, int, int], int] = (
    PATH_SLUG,
    "أنظمة التكييف والتبريد",
    "HVAC Systems",
    "من أساسيات الحرارة إلى دورة التبريد، ثم تختار بين الأنظمة السكنية والتجارية.",
    "From the basics of heat to the refrigeration cycle, then you choose between"
    " residential and commercial systems.",
    "live",
    "beginner",
    "seed/hvac-basics/640/360",
    "mechanical-engineering",
    TRAINER_SLUG,
    (12, 40, 90),
    4,
)

# roadmaps.seed._t(slug, title ar, title en, step, position)
TOPICS: tuple[tuple[str, str, str, int, int], ...] = (
    ("heat-basics", "أساسيات الحرارة", "Heat basics", 1, 1),
    ("refrigeration-cycle", "دورة التبريد", "The refrigeration cycle", 2, 1),
    ("residential", "الأنظمة السكنية", "Residential systems", 4, 1),
    ("commercial", "الأنظمة التجارية", "Commercial systems", 4, 2),
)

# roadmap_map.seed.Node(slug, x, y, (description ar, en), after, special)
NODES: tuple[tuple[str, int, int, Pair, tuple[str, ...], tuple[str, str, str, int] | None], ...] = (
    (
        "heat-basics",
        110,
        90,
        (
            "كيف تنتقل الحرارة وكيف نقيس درجتها وضغطها.",
            "How heat moves and how temperature and pressure are measured.",
        ),
        (),
        None,
    ),
    (
        "refrigeration-cycle",
        310,
        90,
        (
            "المكثّف والمبخّر والضاغط وصمام التمدد: كيف تُنقل الحرارة إلى الخارج.",
            "Condenser, evaporator, compressor and expansion valve: how heat is moved outside.",
        ),
        ("heat-basics",),
        None,
    ),
    (
        "fork",
        730,
        345,
        (
            "هنا ينقسم الطريق. اختر الفرع الأقرب لما تحبّ أن تعمل عليه.",
            "The road splits here. Choose the branch closest to the work you want to do.",
        ),
        ("refrigeration-cycle",),
        ("fork", "اختر اتجاهك", "Choose your direction", 3),
    ),
    (
        "residential",
        540,
        250,
        (
            "مكيّفات المنازل: اختيار السعة والتركيب والصيانة الدورية.",
            "Home air conditioners: sizing, installation and routine maintenance.",
        ),
        ("fork",),
        None,
    ),
    (
        "commercial",
        540,
        440,
        (
            "أنظمة المباني الكبيرة: المبرّدات المركزية ووحدات مناولة الهواء.",
            "Large-building systems: central chillers and air handling units.",
        ),
        ("fork",),
        None,
    ),
    (
        "milestone",
        360,
        345,
        ("محطة نهاية المرحلة الأولى.", "The end of the first stage."),
        ("residential", "commercial"),
        ("milestone", "جاهز لمساعدة فني تكييف", "Ready to assist an HVAC technician", 4),
    ),
)

LAST_REVIEWED = (2026, 10, 12)

SOURCE = "https://www.energy.gov/energysaver/heating-and-cooling"
REFRIGERATION_SOURCE = "https://www.energy.gov/energysaver/air-conditioning"


def _level(
    summary: Pair,
    hours: int,
    outcomes: tuple[Pair, ...],
    checklist: tuple[Pair, ...],
    resource: ResourceSample,
) -> LevelSample:
    """One depth with a single resource."""
    return LevelSample(summary, hours, outcomes, checklist, (resource,))


def _article(title: Pair, url: str, meta: Pair, about: Pair) -> ResourceSample:
    """A reading resource with a done-when line."""
    return ResourceSample(
        "article",
        title,
        url,
        meta,
        about,
        (),
        (),
        (
            "أنهيت القراءة وشرحتها بكلماتك.",
            "You finished reading and can explain it in your words.",
        ),
    )


HEAT_BASICS = (
    _level(
        ("الحد الأدنى: افهم الحرارة ودرجتها.", "Minimum: understand heat and temperature."),
        3,
        (("تفرّق بين الحرارة ودرجة الحرارة", "You tell heat from temperature"),),
        (("اقرأ المقال", "Read the article"),),
        _article(
            ("كيف تعمل أنظمة التدفئة والتبريد", "How heating and cooling systems work"),
            SOURCE,
            ("قراءة · 20 د", "Reading · 20 min"),
            ("مدخل مبسّط إلى انتقال الحرارة.", "A plain introduction to how heat moves."),
        ),
    ),
    _level(
        ("معرفة عملية: وحدات القياس والضغط.", "Working knowledge: units and pressure."),
        9,
        (("تقرأ مقياس الضغط ودرجة الحرارة", "You read a pressure gauge and a thermometer"),),
        (("حلّ تمارين الوحدات", "Solve the unit exercises"),),
        _article(
            ("وحدات الحرارة والضغط", "Units of heat and pressure"),
            SOURCE,
            ("قراءة · 45 د", "Reading · 45 min"),
            ("تمارين على التحويل بين الوحدات.", "Exercises on converting between units."),
        ),
    ),
    _level(
        ("إتقان: حساب الحمل الحراري لغرفة.", "Mastery: work out the heat load of a room."),
        20,
        (("تحسب الحمل الحراري لغرفة", "You calculate the heat load of a room"),),
        (("احسب حمل غرفتك", "Calculate the load of your own room"),),
        _article(
            ("حساب الحمل الحراري", "Calculating the heat load"),
            SOURCE,
            ("قراءة · 90 د", "Reading · 90 min"),
            ("خطوات حساب الحمل لغرفة سكنية.", "The steps to size the load of a home room."),
        ),
    ),
)

REFRIGERATION_CYCLE = (
    _level(
        ("الحد الأدنى: تعرّف مكوّنات الدورة.", "Minimum: know the parts of the cycle."),
        4,
        (("تسمّي المكوّنات الأربعة وترتّبها", "You name the four parts and put them in order"),),
        (("ارسم الدورة من الذاكرة", "Draw the cycle from memory"),),
        _article(
            ("دورة التبريد في صفحة", "The refrigeration cycle on one page"),
            REFRIGERATION_SOURCE,
            ("قراءة · 25 د", "Reading · 25 min"),
            ("المكثّف والمبخّر والضاغط والصمام.", "Condenser, evaporator, compressor and valve."),
        ),
    ),
    _level(
        ("معرفة عملية: اتبع المبرّد عبر الدورة.", "Working knowledge: follow the refrigerant."),
        12,
        (("تشرح تغيّر حالة المبرّد في كل مكوّن", "You explain the refrigerant's state in each part"),),
        (("حلّ مسألة دورة كاملة", "Solve one full-cycle problem"),),
        _article(
            ("حالة المبرّد في كل مكوّن", "The refrigerant's state in each part"),
            REFRIGERATION_SOURCE,
            ("قراءة · 60 د", "Reading · 60 min"),
            ("رسم بياني للضغط والانثالبي.", "A pressure-enthalpy chart walkthrough."),
        ),
    ),
    _level(
        ("إتقان: تشخيص عطل في الدورة.", "Mastery: diagnose a fault in the cycle."),
        24,
        (("تستدل على العطل من قراءات الضغط", "You trace a fault from pressure readings"),),
        (("شخّص ثلاث حالات", "Diagnose three cases"),),
        _article(
            ("تشخيص أعطال التكييف", "Diagnosing air-conditioning faults"),
            REFRIGERATION_SOURCE,
            ("قراءة · 2 س", "Reading · 2 h"),
            ("حالات عطل شائعة وقراءاتها.", "Common faults and the readings they give."),
        ),
    ),
)

# Topic slug -> its levels; every other HVAC topic has none yet.
LEVELS: dict[str, tuple[LevelSample, ...]] = {
    "heat-basics": HEAT_BASICS,
    "refrigeration-cycle": REFRIGERATION_CYCLE,
}
