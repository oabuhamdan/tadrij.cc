"""The SEO Mastery path: how search works, keywords, on-page, technical, links and measurement.

Every url was opened when the path was written; YouTube ids were confirmed through oEmbed.
"""

from datetime import date

from app.roadmap_map.level_samples import LevelSample as L
from app.starter_paths.definitions import StarterPath, StarterTopic, article, video

AHREFS = "Ahrefs"
GOOGLE = "Google Search Central"

HOW_SEARCH_WORKS = StarterTopic(
    "how-search-works",
    ("كيف تعمل محركات البحث", "How search engines work"),
    ("آلية البحث", "How search works"),
    (
        "الزحف والفهرسة والترتيب: ما الذي يحدث بين سؤال الباحث ونتيجته.",
        "Crawling, indexing and ranking: what happens between a question and its answer.",
    ),
    110,
    90,
    (
        L(
            (
                "افهم كيف يجد جوجل الصفحات ويحفظها ويعرضها.",
                "Understand how Google finds, stores and shows pages.",
            ),
            3,
            (
                ("تشرح الزحف والفهرسة والتقديم", "Explain crawling, indexing and serving"),
                ("تعرف لماذا قد لا تظهر صفحة جديدة", "Know why a new page may not show up"),
            ),
            (
                ("شاهدت فيديو الزحف وفيديو الفهرسة", "Watched the crawling and indexing videos"),
                ("قرأت شرح آلية عمل البحث", "Read the how-search-works guide"),
            ),
            (
                video(
                    "JuK7NnfyEuc",
                    ("كيف يزحف جوجل إلى الصفحات", "How Google Search crawls pages"),
                    GOOGLE,
                ),
                video(
                    "pe-NSvBTg2o",
                    ("كيف يفهرس جوجل الصفحات", "How Google Search indexes pages"),
                    GOOGLE,
                ),
                article(
                    "https://developers.google.com/search/docs/fundamentals/how-search-works",
                    ("كيف يعمل بحث جوجل", "In-depth guide to how Google Search works"),
                    GOOGLE,
                ),
            ),
        ),
        L(
            (
                "خذ الصورة الكاملة لتحسين محركات البحث من الألف إلى الياء.",
                "Get the full picture of SEO from start to finish.",
            ),
            6,
            (
                ("تعرف مكوّنات السيو الأربعة", "Know the four parts of SEO"),
                ("تضع خطة أولية لموقع", "Draft a first plan for a site"),
            ),
            (
                ("أنهيت دورة السيو للمبتدئين", "Finished the SEO course for beginners"),
                ("قرأت دليل جوجل لبدء السيو", "Read Google's SEO starter guide"),
            ),
            (
                video(
                    "xsVTqzratPs",
                    (
                        "دورة السيو الكاملة للمبتدئين",
                        "Complete SEO Course for Beginners: Learn to Rank #1 in Google",
                    ),
                    AHREFS,
                ),
                article(
                    "https://developers.google.com/search/docs/fundamentals/seo-starter-guide",
                    ("دليل جوجل لبدء السيو", "Google's SEO starter guide"),
                    GOOGLE,
                ),
            ),
        ),
        L(
            (
                "اقرأ عن تقنيات المحرك وعلامات الجودة التي يبحث عنها.",
                "Read how engines operate and the quality signals they look for.",
            ),
            6,
            (
                ("تفرّق بين الترتيب العضوي والإعلاني", "Tell organic from paid results"),
                (
                    "تفسّر لماذا يتفوق محتوى على آخر",
                    "Explain why one piece of content outranks another",
                ),
            ),
            (
                ("قرأت دليل Moz للمبتدئين", "Read Moz's beginner's guide"),
                ("قرأت إرشادات المحتوى المفيد", "Read the helpful-content guidance"),
            ),
            (
                article(
                    "https://moz.com/beginners-guide-to-seo/how-search-engines-operate",
                    ("كيف تعمل محركات البحث", "How search engines operate"),
                    "Moz",
                ),
                article(
                    "https://developers.google.com/search/docs/fundamentals/creating-helpful-content",
                    (
                        "إنشاء محتوى مفيد يضع الناس أولاً",
                        "Creating helpful, reliable, people-first content",
                    ),
                    GOOGLE,
                ),
            ),
        ),
    ),
)

KEYWORDS = StarterTopic(
    "keyword-research",
    ("البحث عن الكلمات المفتاحية", "Keyword research"),
    ("الكلمات المفتاحية", "Keywords"),
    (
        "اعرف ماذا يكتب الناس فعلاً، وماذا يريدون من وراء ذلك.",
        "Find out what people really type, and what they want behind it.",
    ),
    310,
    90,
    (
        L(
            (
                "حلّل نيّة الباحث واختر كلمات تستحق الاستهداف.",
                "Analyse searcher intent and pick keywords worth targeting.",
            ),
            4,
            (
                ("تحدد نيّة البحث لكلمة", "Identify the intent behind a keyword"),
                ("تقيّم صعوبة الترتيب والحجم", "Weigh ranking difficulty against volume"),
            ),
            (
                ("شاهدت درس نيّة الباحث", "Watched the searcher-intent lesson"),
                ("أعددت قائمة من عشر كلمات لموقعي", "Built a list of ten keywords for my site"),
            ),
            (
                video(
                    "zXPZ0L2cOw4",
                    (
                        "البحث عن الكلمات المفتاحية: تحليل نيّة الباحث",
                        "Keyword Research Pt 1: How to Analyze Searcher Intent",
                    ),
                    AHREFS,
                ),
                article(
                    "https://ahrefs.com/blog/keyword-research/",
                    ("دليل البحث عن الكلمات المفتاحية", "Keyword research: the beginner's guide"),
                    AHREFS,
                ),
            ),
        ),
        L(
            (
                "نظّم كلماتك في مجموعات تغطي موضوعاً كاملاً.",
                "Group your keywords into clusters that cover a whole topic.",
            ),
            4,
            (
                ("تجمع الكلمات حسب الموضوع", "Group keywords by topic"),
                ("تخطط محتوى يغطي كل مجموعة", "Plan content to cover each group"),
            ),
            (
                ("قرأت فصل الكلمات المفتاحية في دليل Moz", "Read Moz's keyword research chapter"),
                ("حوّلت قائمتي إلى خطة محتوى", "Turned my list into a content plan"),
            ),
            (
                article(
                    "https://moz.com/beginners-guide-to-seo/keyword-research",
                    ("البحث عن الكلمات المفتاحية", "Keyword research"),
                    "Moz",
                ),
            ),
        ),
    ),
)

ON_PAGE = StarterTopic(
    "on-page-seo",
    ("تحسين الصفحة", "On-page SEO"),
    ("تحسين الصفحة", "On-page"),
    (
        "اكتب عناوين ومحتوى يجيب عن نيّة الباحث بوضوح.",
        "Write titles and content that answer the searcher's intent clearly.",
    ),
    510,
    90,
    (
        L(
            (
                "حسّن عنوان الصفحة ووصفها ومحتواها لكلمة مستهدفة.",
                "Optimise a page's title, description and content for one keyword.",
            ),
            4,
            (
                ("تكتب عنواناً ووصفاً جذّابين", "Write a title and description that earn clicks"),
                ("ترتّب العناوين الفرعية جيداً", "Structure headings well"),
            ),
            (
                ("شاهدت درسَي تحسين الصفحة", "Watched both on-page lessons"),
                ("حسّنت صفحة واحدة من موقعي", "Optimised one page of my site"),
            ),
            (
                video("lu9-GvQGZAE", ("ما هو تحسين الصفحة", "What is On-Page SEO"), AHREFS),
                video(
                    "IrFAeQgzE7w",
                    (
                        "كيف تحسّن صفحة لكلمة مفتاحية",
                        "On-Page SEO Pt 2: How to Optimize a Page for a Keyword",
                    ),
                    AHREFS,
                ),
                article(
                    "https://ahrefs.com/blog/on-page-seo/",
                    ("دليل تحسين الصفحة", "On-page SEO: the beginner's guide"),
                    AHREFS,
                ),
            ),
        ),
        L(
            (
                "اجعل المحتوى مفيداً وصادقاً وأسلوب العنوان سليماً.",
                "Make content helpful and honest, and get your title links right.",
            ),
            5,
            (
                ("تكتب محتوى يضع القارئ أولاً", "Write people-first content"),
                (
                    "تفهم كيف يختار جوجل عنوان النتيجة",
                    "Understand how Google picks a result's title",
                ),
            ),
            (
                ("قرأت إرشادات عناوين النتائج", "Read the title link guidance"),
                ("أعدت كتابة عنوانين ضعيفين", "Rewrote two weak titles"),
            ),
            (
                article(
                    "https://developers.google.com/search/docs/appearance/title-link",
                    (
                        "روابط العنوان في نتائج البحث",
                        "Influence your title links in search results",
                    ),
                    GOOGLE,
                ),
            ),
        ),
    ),
)

TECHNICAL = StarterTopic(
    "technical-seo",
    ("السيو التقني", "Technical SEO"),
    ("السيو التقني", "Technical"),
    (
        "اجعل موقعك سهل الزحف سريعاً وقابلاً للفهم لمحركات البحث.",
        "Make your site easy to crawl, fast and understandable to search engines.",
    ),
    510,
    250,
    (
        L(
            (
                "افهم أساسيات السيو التقني وما يمنع الزحف والفهرسة.",
                "Learn technical SEO basics and what blocks crawling and indexing.",
            ),
            4,
            (
                ("تعرف أسباب عدم الفهرسة", "Know why pages fail to get indexed"),
                ("تفحص موقعك بقائمة تقنية", "Check your site against a technical checklist"),
            ),
            (
                (
                    "شاهدت درس أفضل ممارسات السيو التقني",
                    "Watched the technical SEO best practices lesson",
                ),
                ("فحصت موقعي بقائمة المقال", "Audited my site with the article's checklist"),
            ),
            (
                video(
                    "RFlpwKQ0bEs",
                    (
                        "أفضل ممارسات السيو التقني للمبتدئين",
                        "Technical SEO Best Practices for Beginners",
                    ),
                    AHREFS,
                ),
                article(
                    "https://ahrefs.com/blog/technical-seo/",
                    ("دليل السيو التقني", "Technical SEO: the beginner's guide"),
                    AHREFS,
                ),
            ),
        ),
        L(
            (
                "أرشد الزاحف: خرائط الموقع وملف robots والتنظيم.",
                "Guide the crawler: sitemaps, robots.txt and structure.",
            ),
            6,
            (
                ("تنشئ خريطة موقع صحيحة", "Create a valid sitemap"),
                (
                    "تكتب قواعد robots دون حجب مهم",
                    "Write robots rules without blocking what matters",
                ),
            ),
            (
                ("قرأت دليل خرائط الموقع", "Read the sitemaps guide"),
                ("أرسلت خريطة موقعي إلى جوجل", "Submitted my sitemap to Google"),
            ),
            (
                article(
                    "https://developers.google.com/search/docs/crawling-indexing/sitemaps/overview",
                    ("نظرة عامة على خرائط الموقع", "Learn about sitemaps"),
                    GOOGLE,
                ),
                article(
                    "https://developers.google.com/search/docs/crawling-indexing/robots/intro",
                    ("مقدمة إلى ملف robots.txt", "Introduction to robots.txt"),
                    GOOGLE,
                ),
            ),
        ),
        L(
            (
                "حسّن سرعة الصفحة والبيانات المنظّمة وتجربة المستخدم.",
                "Improve page speed, structured data and user experience.",
            ),
            8,
            (
                ("تقيس Core Web Vitals وتحسّنها", "Measure and improve Core Web Vitals"),
                ("تضيف بيانات منظّمة صحيحة", "Add valid structured data"),
            ),
            (
                ("شاهدت شرح Core Web Vitals", "Watched the Core Web Vitals explainer"),
                ("أضفت بيانات منظّمة لصفحة واختبرتها", "Added and tested structured data on a page"),
            ),
            (
                video(
                    "F0NYT7DIlDQ",
                    (
                        "فهم الأداء عبر Core Web Vitals",
                        "Understanding performance with Core Web Vitals",
                    ),
                    "Chrome for Developers",
                ),
                article(
                    "https://web.dev/articles/vitals",
                    ("أساسيات مؤشرات Web Vitals", "Web Vitals"),
                    "web.dev",
                ),
                article(
                    "https://developers.google.com/search/docs/appearance/structured-data/intro-structured-data",
                    ("مقدمة إلى البيانات المنظّمة", "Intro to structured data"),
                    GOOGLE,
                ),
            ),
        ),
    ),
)

LINKS = StarterTopic(
    "link-building",
    ("بناء الروابط", "Link building"),
    ("الروابط", "Links"),
    (
        "اكسب روابط من مواقع موثوقة تشير إلى أن محتواك يستحق.",
        "Earn links from trusted sites that signal your content is worth it.",
    ),
    310,
    250,
    (
        L(
            (
                "افهم ما الرابط الخلفي ولماذا يهم الترتيب.",
                "Understand what a backlink is and why it matters for ranking.",
            ),
            3,
            (
                ("تشرح قيمة الرابط الخلفي", "Explain a backlink's value"),
                ("تميز الرابط الجيد من الضعيف", "Tell a good link from a weak one"),
            ),
            (
                ("شاهدت درس مقدمة بناء الروابط", "Watched the link building intro"),
                ("قرأت ما هي الروابط الخلفية", "Read what backlinks are"),
            ),
            (
                video(
                    "oFyF417Q0oM",
                    (
                        "ما هو بناء الروابط ولماذا يهم",
                        "What is Link Building and Why is it Important?",
                    ),
                    AHREFS,
                ),
                article(
                    "https://ahrefs.com/blog/what-are-backlinks/",
                    ("ما هي الروابط الخلفية", "What are backlinks?"),
                    AHREFS,
                ),
            ),
        ),
        L(
            (
                "اعتمد ثلاث استراتيجيات واقعية لكسب الروابط.",
                "Use three realistic strategies to earn links.",
            ),
            4,
            (
                ("تحدد أهدافاً لطلب الروابط", "Pick sensible targets for outreach"),
                ("تعرف ما يجعل الرابط جيداً", "Know what makes a link good"),
            ),
            (
                ("شاهدت درسَي الاستراتيجيات والجودة", "Watched the strategies and quality lessons"),
                ("وضعت قائمة بعشرة مواقع مستهدفة", "Listed ten target sites"),
            ),
            (
                video(
                    "5lkzCLsOKrI",
                    (
                        "ثلاث استراتيجيات لكسب الروابط الخلفية",
                        "3 Link Building Strategies to Get Backlinks",
                    ),
                    AHREFS,
                ),
                video(
                    "Yf1Bc3JsTSA",
                    ("ما الذي يجعل الرابط الخلفي جيداً", 'What makes a backlink "Good"?'),
                    AHREFS,
                ),
            ),
        ),
        L(
            (
                "خذ الدليل الكامل لبناء الروابط وطبّقه على مشروعك.",
                "Take the full link building guide and apply it to your project.",
            ),
            5,
            (
                ("تنفّذ حملة تواصل صغيرة", "Run a small outreach campaign"),
                ("تتجنب ممارسات الروابط المخالفة", "Avoid link practices that break the rules"),
            ),
            (
                ("قرأت الدليل الكامل", "Read the complete guide"),
                ("أرسلت خمس رسائل تواصل", "Sent five outreach emails"),
            ),
            (
                article(
                    "https://ahrefs.com/blog/link-building/",
                    ("دليل بناء الروابط الكامل", "Link building: the complete guide"),
                    AHREFS,
                ),
            ),
        ),
    ),
)

MEASURE = StarterTopic(
    "measure-and-grow",
    ("القياس والنمو", "Measure and grow"),
    ("القياس", "Measure"),
    (
        "اقرأ تقارير Search Console وحوّل الأرقام إلى قرارات.",
        "Read Search Console reports and turn numbers into decisions.",
    ),
    110,
    250,
    (
        L(
            (
                "اربط موقعك بـ Search Console واقرأ تقاريره الأساسية.",
                "Connect your site to Search Console and read its core reports.",
            ),
            3,
            (
                ("تتحقق من ملكية الموقع", "Verify ownership of a site"),
                ("تقرأ تقرير الأداء والفهرسة", "Read the performance and indexing reports"),
            ),
            (
                ("شاهدت مقدمة Search Console", "Watched the Search Console intro"),
                ("أضفت موقعي وتحققت منه", "Added and verified my site"),
            ),
            (
                video(
                    "ONr5Z7VhNFI",
                    ("مقدمة إلى Google Search Console", "Intro to Google Search Console"),
                    GOOGLE,
                ),
                video(
                    "atu3R1rwio4",
                    (
                        "Search Console للمبتدئين في خمس دقائق",
                        "Google Search Console Tutorial for Beginners - in 5 Minutes!",
                    ),
                    "Michael Miello",
                ),
            ),
        ),
        L(
            (
                "حلّل تقرير الأداء: النقرات والظهور والاستعلامات.",
                "Analyse the performance report: clicks, impressions and queries.",
            ),
            4,
            (
                ("تجد الصفحات التي تستحق التحسين", "Find pages worth improving"),
                ("تتابع أثر تغيير على النتائج", "Track a change's effect on results"),
            ),
            (
                ("قرأت شرح تقرير الأداء", "Read the performance report guide"),
                ("حددت ثلاث صفحات لتحسينها", "Picked three pages to improve"),
            ),
            (
                article(
                    "https://support.google.com/webmasters/answer/7576553",
                    ("تقرير الأداء لنتائج البحث", "Performance report for Search results"),
                    "Search Console Help",
                ),
            ),
        ),
    ),
)

PATH = StarterPath(
    "seo-mastery",
    ("إتقان السيو", "SEO Mastery"),
    (
        "افهم كيف تعمل محركات البحث، ثم أتقن الكلمات المفتاحية والمحتوى والجانب التقني"
        " وبناء الروابط وقياس النتائج، بمصادر مجانية من الإنترنت.",
        "Understand how search engines work, then master keywords, content, technical SEO, link"
        " building and measurement, using free resources from around the web.",
    ),
    "marketing",
    "beginner",
    (21, 50, 69),
    11,
    date(2026, 12, 4),
    (HOW_SEARCH_WORKS, KEYWORDS, ON_PAGE, TECHNICAL, LINKS, MEASURE),
)
