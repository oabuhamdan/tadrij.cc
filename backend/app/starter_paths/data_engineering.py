"""The Data Engineering path: SQL, Python, modeling, pipelines, Spark and Kafka.

Every url was opened when the path was written; YouTube ids were confirmed through oEmbed.
"""

from datetime import date

from app.roadmap_map.level_samples import LevelSample as L
from app.starter_paths.definitions import StarterPath, StarterTopic, article, video

FCC = "freeCodeCamp"

SQL = StarterTopic(
    "sql",
    ("SQL وقواعد البيانات العلائقية", "SQL and relational databases"),
    ("SQL", "SQL"),
    (
        "اسأل قواعد البيانات واكتب استعلامات تجمع الجداول وتلخّصها.",
        "Query relational databases: joins, filters and aggregates.",
    ),
    110,
    90,
    (
        L(
            (
                "اكتب استعلامات SQL الأساسية وصمّم جداول بسيطة.",
                "Write basic SQL queries and design simple tables.",
            ),
            8,
            (
                ("تنشئ جداول وتدخل بياناتها", "Create tables and load data into them"),
                ("تستعلم وتفلتر وتجمع النتائج", "Query, filter and aggregate results"),
            ),
            (
                (
                    "أنجزت أمثلة الدورة على قاعدة بيانات",
                    "Followed the course examples on a database",
                ),
                ("كتبت استعلاماً يجمع جدولين", "Wrote a query that joins two tables"),
            ),
            (
                video(
                    "HXV3zeQKqGY",
                    (
                        "دورة SQL الكاملة لقواعد البيانات للمبتدئين",
                        "SQL Tutorial - Full Database Course for Beginners",
                    ),
                    FCC,
                ),
                article(
                    "https://www.postgresql.org/docs/current/tutorial.html",
                    ("الدليل التعليمي الرسمي لـ PostgreSQL", "The official PostgreSQL tutorial"),
                    "PostgreSQL",
                ),
            ),
        ),
        L(
            (
                "اكتب استعلامات متوسطة التعقيد: تجميع ونوافذ واستعلامات فرعية.",
                "Write mid-level queries: grouping, windows and subqueries.",
            ),
            12,
            (
                ("تستعمل GROUP BY والاستعلامات الفرعية", "Use GROUP BY and subqueries"),
                ("تقرأ خطة تنفيذ الاستعلام", "Read a query plan"),
            ),
            (
                (
                    "حللت جدولاً بثلاثة استعلامات مختلفة",
                    "Analysed one table with three different queries",
                ),
                ("جرّبت EXPLAIN على استعلام بطيء", "Tried EXPLAIN on a slow query"),
            ),
            (
                article(
                    "https://www.postgresqltutorial.com/",
                    ("دروس PostgreSQL خطوة بخطوة", "PostgreSQL tutorials, step by step"),
                    "PostgreSQL Tutorial",
                ),
            ),
        ),
        L(
            (
                "افهم الفهارس وكيف تجعل الاستعلام أسرع.",
                "Understand indexes and what makes a query fast.",
            ),
            15,
            (
                ("تصمّم فهرساً مناسباً لاستعلام", "Design a fitting index for a query"),
                ("تشرح لماذا يتجاهل المحرّك فهرساً", "Explain why the engine ignores an index"),
            ),
            (
                ("قرأت فصل البنية الداخلية للفهرس", "Read the chapter on how an index is built"),
                ("سرّعت استعلاماً حقيقياً بفهرس", "Sped up a real query with an index"),
            ),
            (
                article(
                    "https://use-the-index-luke.com/",
                    (
                        "دليل الفهارس: كل ما يحتاجه المطوّر",
                        "Use The Index, Luke: a guide to database indexing",
                    ),
                    "Markus Winand",
                ),
            ),
        ),
    ),
)

PYTHON = StarterTopic(
    "python",
    ("Python للبيانات", "Python for data"),
    ("Python", "Python"),
    (
        "اكتب سكربتات تقرأ البيانات وتنظّفها وتحوّلها.",
        "Write scripts that read, clean and reshape data.",
    ),
    310,
    90,
    (
        L(
            (
                "تعلّم أساسيات لغة Python وكتابة برامج صغيرة.",
                "Learn the basics of Python and write small programs.",
            ),
            12,
            (
                ("تستعمل المتغيرات والحلقات والدوال", "Use variables, loops and functions"),
                ("تقرأ ملفات وتكتبها", "Read and write files"),
            ),
            (
                ("أكملت دورة Python كاملة", "Finished a full Python course"),
                ("كتبت سكربتاً يعالج ملف CSV", "Wrote a script that processes a CSV file"),
            ),
            (
                video(
                    "rfscVS0vtbw",
                    (
                        "تعلّم Python: دورة كاملة للمبتدئين",
                        "Learn Python - Full Course for Beginners",
                    ),
                    FCC,
                ),
                article(
                    "https://docs.python.org/3/tutorial/",
                    ("الدليل الرسمي للغة Python", "The official Python tutorial"),
                    "Python docs",
                ),
            ),
        ),
        L(
            (
                "حلّل الجداول بمكتبة pandas ونظّف البيانات.",
                "Analyse tables with pandas and clean data.",
            ),
            16,
            (
                ("تنظّف بيانات ناقصة ومكررة", "Clean missing and duplicate data"),
                ("تجمع الجداول وتلخّصها بـ pandas", "Join and summarise tables with pandas"),
            ),
            (
                ("حمّلت مجموعة بيانات حقيقية", "Loaded a real dataset"),
                ("كتبت دالة تنظيف قابلة لإعادة الاستخدام", "Wrote a reusable cleaning function"),
            ),
            (
                video(
                    "LHBE6Q9XlzI",
                    (
                        "Python لعلم البيانات: pandas وNumPy وMatplotlib",
                        "Python for Data Science - Course for Beginners",
                    ),
                    FCC,
                ),
                article(
                    "https://pandas.pydata.org/docs/user_guide/10min.html",
                    ("عشر دقائق مع pandas", "10 minutes to pandas"),
                    "pandas docs",
                ),
            ),
        ),
    ),
)

MODELING = StarterTopic(
    "data-modeling",
    ("Data Modeling وData Warehousing", "Data modeling and warehousing"),
    ("النمذجة", "Modeling"),
    (
        "صمّم جداول Fact وDimension وطبقات التخزين.",
        "Design fact and dimension tables and storage layers.",
    ),
    510,
    90,
    (
        L(
            (
                "افهم الـ Star Schema وجداول Fact وDimension.",
                "Understand the star schema, fact tables and dimensions.",
            ),
            5,
            (
                ("تفرّق بين Fact وDimension", "Tell a fact from a dimension"),
                ("ترسم Star Schema لعمل تجاري بسيط", "Draw a star schema for a simple business"),
            ),
            (
                ("شاهدت شرح الـ Star Schema", "Watched the star schema walkthrough"),
                ("رسمت مخططاً لمتجر إلكتروني", "Sketched a schema for an online shop"),
            ),
            (
                video(
                    "gRE3E7VUzRU",
                    (
                        "Data Modeling: الـ Star Schema بأسلوب كيمبال",
                        "Data Modeling Tutorial: Star Schema (aka Kimball Approach)",
                    ),
                    "Kahan Data Solutions",
                ),
                article(
                    "https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/",
                    (
                        "تقنيات Dimensional Modeling عند كيمبال",
                        "Kimball's dimensional modeling techniques",
                    ),
                    "Kimball Group",
                ),
            ),
        ),
        L(
            (
                "ابنِ Data Warehouse صغيراً من جداول المصدر.",
                "Build a small warehouse from source tables.",
            ),
            8,
            (
                ("تحوّل جداول تشغيلية إلى Star Schema", "Turn operational tables into a star model"),
                ("تقرر حبيبة الجدول بوعي", "Choose a table's grain deliberately"),
            ),
            (
                ("أنشأت جدول حقائق وبُعدين", "Created one fact table and two dimensions"),
                ("كتبت استعلام تقرير فوقها", "Wrote a report query on top of them"),
            ),
            (
                video(
                    "A74ZLOKKJvE",
                    (
                        "Data Warehouse: كيف تنشئ Star Schema",
                        "Data Warehouse: How to Create a Star Schema",
                    ),
                    "Monadonna",
                ),
            ),
        ),
        L(
            (
                "نظّم الـ Warehouse في طبقات: برونزية وفضية وذهبية.",
                "Organise the warehouse in layers: bronze, silver, gold.",
            ),
            10,
            (
                ("تشرح هندسة الطبقات المتدرجة", "Explain the medallion layer design"),
                ("تقرر أين يُنظَّف كل شيء", "Decide where each kind of cleaning belongs"),
            ),
            (
                ("قرأت شرح الطبقات", "Read the layer explanation"),
                ("وزّعت مشروعي على الطبقات الثلاث", "Mapped my project onto the three layers"),
            ),
            (
                article(
                    "https://www.databricks.com/glossary/medallion-architecture",
                    ("هندسة الطبقات المتدرجة (Medallion)", "What is a medallion architecture?"),
                    "Databricks",
                ),
            ),
        ),
    ),
)

PIPELINES = StarterTopic(
    "pipelines",
    ("Data Pipelines: Docker وAirflow وdbt", "Data pipelines: Docker, Airflow and dbt"),
    ("Pipelines", "Pipelines"),
    (
        "اجعل نقل البيانات وتحويلها مؤتمتاً ومجدولاً وقابلاً للاختبار.",
        "Make moving and transforming data automated, scheduled and testable.",
    ),
    510,
    250,
    (
        L(
            (
                "ابنِ أول Data Pipeline وشغّله في حاويات Docker.",
                "Build a first data pipeline and run it in Docker containers.",
            ),
            10,
            (
                (
                    "تشغّل قاعدة بيانات وخدماتك في Docker",
                    "Run a database and your services in Docker",
                ),
                ("تفهم الفرق بين ETL وELT", "Understand the difference between ETL and ELT"),
            ),
            (
                (
                    "أكملت دورة هندسة البيانات للمبتدئين",
                    "Finished the data engineering course for beginners",
                ),
                ("شغّلت مشروعاً بحاويات على جهازي", "Ran a containerised project on my machine"),
            ),
            (
                video(
                    "PHsC_t0j1dU",
                    ("دورة هندسة البيانات للمبتدئين", "Data Engineering Course for Beginners"),
                    FCC,
                ),
                video(
                    "nAHx_uSBfTg",
                    (
                        "Docker للمبتدئين: نسخة مجال البيانات",
                        "Docker Tutorial for Beginners (DATA DOMAIN EDITION)",
                    ),
                    "Ansh Lamba",
                ),
            ),
        ),
        L(
            (
                "جدول خطوطك بـ Airflow وراقبها.",
                "Schedule your pipelines with Airflow and watch them run.",
            ),
            14,
            (
                ("تكتب DAG يعمل يومياً", "Write a DAG that runs daily"),
                ("تعيد تشغيل مهمة فاشلة", "Re-run a failed task"),
            ),
            (
                ("ثبّتت Airflow محلياً", "Installed Airflow locally"),
                ("جدولت سكربت Python من الأسبوع السابق", "Scheduled an earlier Python script"),
            ),
            (
                video(
                    "K9AnJ9_ZAXE",
                    (
                        "Airflow للمبتدئين: دورة كاملة",
                        "Airflow Tutorial for Beginners - Full Course in 2 Hours 2022",
                    ),
                    "coder2j",
                ),
                article(
                    "https://airflow.apache.org/docs/apache-airflow/stable/tutorial/fundamentals.html",
                    ("أساسيات Airflow: أول DAG", "Airflow fundamentals: your first DAG"),
                    "Apache Airflow",
                ),
            ),
        ),
        L(
            (
                "حوّل البيانات داخل الـ Warehouse بـ dbt مع اختبارات.",
                "Transform data inside the warehouse with dbt, with tests.",
            ),
            16,
            (
                ("تكتب نماذج dbt واختباراتها", "Write dbt models and their tests"),
                ("توثّق نماذجك", "Document your models"),
            ),
            (
                ("أنشأت مشروع dbt", "Created a dbt project"),
                ("أضفت اختبار جودة لعمود", "Added a quality test to a column"),
            ),
            (
                video(
                    "toSAAgLUHuk",
                    (
                        "dbt للمبتدئين: دورة سريعة (dbt Core)",
                        "dbt (data build tool) Crash Course For Beginners (dbt Core)",
                    ),
                    "Jie Jenn",
                ),
                article(
                    "https://docs.getdbt.com/docs/build/models",
                    ("نماذج dbt في الوثائق الرسمية", "dbt models in the official docs"),
                    "dbt Docs",
                ),
            ),
        ),
    ),
)

SPARK = StarterTopic(
    "spark",
    ("معالجة الـ Big Data بـ Spark", "Big data processing with Spark"),
    ("Spark", "Spark"),
    (
        "عالج بيانات أكبر من ذاكرة جهاز واحد بالتوزيع على عدة أجهزة.",
        "Process data larger than one machine's memory by spreading it across many.",
    ),
    310,
    250,
    (
        L(
            (
                "شغّل أول مهمة PySpark واستعلم بـ Spark SQL.",
                "Run a first PySpark job and query with Spark SQL.",
            ),
            8,
            (
                ("تنشئ DataFrame وتفلتره", "Create and filter a DataFrame"),
                ("تستعمل Spark SQL", "Use Spark SQL"),
            ),
            (
                ("شغّلت Spark محلياً", "Ran Spark locally"),
                ("أعدت استعلام SQL قديماً بـ Spark", "Rewrote an old SQL query in Spark"),
            ),
            (
                video("_C8kWso4ne4", ("دورة PySpark", "PySpark Tutorial"), FCC),
                article(
                    "https://spark.apache.org/docs/latest/sql-getting-started.html",
                    ("البدء مع Spark SQL", "Getting started with Spark SQL"),
                    "Apache Spark",
                ),
            ),
        ),
        L(
            (
                "ابنِ تحويلات متقدمة وافهم كيف يوزّع Spark العمل.",
                "Build advanced transformations and see how Spark spreads the work.",
            ),
            12,
            (
                ("تستعمل التجميع والنوافذ والاتصالات", "Use aggregations, windows and joins"),
                ("تقرأ واجهة Spark UI", "Read the Spark UI"),
            ),
            (
                ("أكملت دورة PySpark كاملة", "Finished a full PySpark course"),
                ("حلّلت مهمة بطيئة في Spark UI", "Inspected a slow job in the Spark UI"),
            ),
            (
                video(
                    "94w6hPk7nkM",
                    (
                        "دورة PySpark الكاملة: من الصفر إلى الاحتراف",
                        "PySpark Tutorial | Full Course (From Zero to Pro!)",
                    ),
                    "Ansh Lamba",
                ),
                article(
                    "https://spark.apache.org/docs/latest/api/python/getting_started/index.html",
                    ("البدء مع PySpark", "Getting started with PySpark"),
                    "Apache Spark",
                ),
            ),
        ),
        L(
            (
                "اضبط أداء Spark: التقسيم والتخزين المؤقت وتوازن الحمل.",
                "Tune Spark: partitioning, caching and balancing the load.",
            ),
            16,
            (
                ("تحدد سبب بطء مهمة", "Find why a job is slow"),
                ("تضبط التقسيم والذاكرة", "Tune partitioning and memory"),
            ),
            (
                ("قرأت دليل الضبط", "Read the tuning guide"),
                (
                    "حسّنت زمن مهمة بقياس قبل وبعد",
                    "Improved a job's time, measured before and after",
                ),
            ),
            (
                video(
                    "5RosqOeJrrs",
                    (
                        "PySpark من الأساس إلى تحسين الأداء مع Spark UI",
                        "PySpark Full Course | Basic to Advanced Optimization with Spark UI",
                    ),
                    "Ease With Data",
                ),
                article(
                    "https://spark.apache.org/docs/latest/tuning.html",
                    ("ضبط أداء Spark", "Tuning Spark"),
                    "Apache Spark",
                ),
            ),
        ),
    ),
)

STREAMING = StarterTopic(
    "streaming",
    ("Streaming مع Kafka", "Streaming with Kafka"),
    ("Kafka", "Kafka"),
    (
        "تعامل مع الأحداث لحظة وقوعها بدلاً من انتظار الدفعة التالية.",
        "Handle events as they happen instead of waiting for the next batch.",
    ),
    110,
    250,
    (
        L(
            (
                "افهم فكرة Event Log والـ Producers والـ Consumers.",
                "Understand the event log, producers and consumers.",
            ),
            6,
            (
                ("تشرح الـ Topics والـ Partitions", "Explain topics and partitions"),
                ("تفرّق بين Queue وPub/Sub", "Tell a queue from publish and subscribe"),
            ),
            (
                ("شاهدت الدورة السريعة", "Watched the crash course"),
                ("رسمت تدفق أحداث لتطبيق أعرفه", "Drew an event flow for an app I know"),
            ),
            (
                video(
                    "R873BlNVUB4",
                    ("دورة Kafka السريعة", "Apache Kafka Crash Course"),
                    "Hussein Nasser",
                ),
                article(
                    "https://kafka.apache.org/intro",
                    ("مدخل إلى Kafka", "Introduction to Apache Kafka"),
                    "Apache Kafka",
                ),
            ),
        ),
        L(
            (
                "شغّل Kafka محلياً واكتب Producer وConsumer.",
                "Run Kafka locally and write a producer and a consumer.",
            ),
            10,
            (
                ("ترسل رسائل وتقرؤها", "Send and read messages"),
                ("تفهم Consumer Groups", "Understand consumer groups"),
            ),
            (
                ("نفّذت البدء السريع", "Followed the quickstart"),
                ("كتبت Consumer بلغة أعرفها", "Wrote a consumer in a language I know"),
            ),
            (
                video(
                    "rBLf8yDk2lw",
                    (
                        "شرح Apache Kafka: لماذا هو سريع وموثوق",
                        "Apache Kafka Explained | What Makes it so Fast and Reliable?",
                    ),
                    "Akamai Developers",
                ),
                article(
                    "https://kafka.apache.org/quickstart",
                    ("البدء السريع مع Kafka", "Apache Kafka quickstart"),
                    "Apache Kafka",
                ),
            ),
        ),
    ),
)

PATH = StarterPath(
    "data-engineering",
    ("هندسة البيانات", "Data Engineering"),
    (
        "من SQL وPython إلى Data Pipelines وSpark وKafka: المسار الذي يبني منك مهندس بيانات،"
        " بمصادر مجانية من الإنترنت.",
        "From SQL and Python to data pipelines, Spark and Kafka: the route that turns you into a"
        " data engineer, using free resources from around the web.",
    ),
    "data",
    "beginner",
    (49, 121, 178),
    10,
    date(2026, 12, 4),
    (SQL, PYTHON, MODELING, PIPELINES, SPARK, STREAMING),
)
