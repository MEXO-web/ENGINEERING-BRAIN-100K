"""مجموعة تقييم مكتوبة من محتوى المصادر قبل أي تشغيل للاسترجاع.

كل سؤال يحمل: النوع (answerable / unanswerable / trap)، التخصص، اللغة،
المرجع الصحيح، ومقطعاً ذهبياً يُعرّف بنص موجود في المصدر (anchor) لا بمعرّف مقطع،
حتى يبقى صالحاً لو تغيّر التقسيم.
"""
from __future__ import annotations

import json
from pathlib import Path

SET_FILE = Path(__file__).resolve().parent / "eval_set.jsonl"

MDN = "https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices"
PY = "https://docs.python.org/3/library/unittest.html"
SQLITE = "https://www.sqlite.org/lang_select.html"
PG = "https://www.postgresql.org/docs/current/indexes-intro.html"
RFC = "https://www.rfc-editor.org/rfc/rfc9110.html"

# (id, type, lang, specialty, question, url, anchor, reference_answer)
ITEMS = [
    # --- WebGL / graphics (MDN) ---
    ("G01", "answerable", "en", "graphics", "What errors can a well-formed WebGL page legitimately produce?", MDN, "OUT_OF_MEMORY", "OUT_OF_MEMORY and CONTEXT_LOST_WEBGL"),
    ("G02", "answerable", "en", "graphics", "How should a WebGL app treat VRAM when budgeting resources?", MDN, "Budget VRAM conservatively", "Budget VRAM conservatively because the maximum cannot be queried portably"),
    ("G03", "answerable", "en", "graphics", "Which call returns WebGL errors and what happens after too many?", MDN, "getError", "getError returns errors; after 32 errors in Firefox messages stop being descriptive"),
    ("G04", "answerable", "en", "graphics", "What is the recommended approach to eliminating WebGL errors?", MDN, "Address and eliminate WebGL errors", "Run without generating any WebGL errors and address them"),
    ("G05", "answerable", "en", "graphics", "What does the guide say about optimizing runtime in WebGL?", MDN, "Optimize runtime", "There is a section on optimizing runtime"),
    ("G06", "answerable", "en", "graphics", "How can compatibility of a WebGL application be improved?", MDN, "Improve compatibility", "The guide has a section on improving compatibility"),
    ("G07", "answerable", "en", "graphics", "Where are WebGL errors reported for a developer to see?", MDN, "Web Console", "Every WebGL error is reported in the Web Console as a JavaScript warning"),
    ("G08", "answerable", "en", "graphics", "What does the guide cover beyond dos and don'ts?", MDN, "not only highlights dos and don'ts", "It details why, across the spectrum of expertise"),
    ("G09", "answerable", "en", "graphics", "What happens in Firefox after thirty-two WebGL errors?", MDN, "32", "WebGL stops generating descriptive messages"),
    ("G10", "answerable", "en", "graphics", "What two error names are the only ones a well-formed page produces?", MDN, "CONTEXT_LOST_WEBGL", "OUT_OF_MEMORY and CONTEXT_LOST_WEBGL"),
    ("G11", "answerable", "en", "graphics", "Is there advice about memory management in the WebGL guide?", MDN, "Optimize memory", "Yes, a section on optimizing memory"),
    ("G12", "answerable", "en", "graphics", "What is the purpose of the WebGL best practices page?", MDN, "recommendations across the spectrum of expertise", "To give recommendations across the spectrum of expertise"),
    # --- Python unittest (testing) ---
    ("T01", "answerable", "en", "testing", "How does unittest discover test modules from the command line?", PY, "Test Discovery", "Using python -m unittest discover"),
    ("T02", "answerable", "en", "testing", "Which method is run before each test method in a TestCase?", PY, "setUp", "setUp runs before each test method"),
    ("T03", "answerable", "en", "testing", "What runs once before all tests in a class?", PY, "setUpClass", "setUpClass runs once before the tests in the class"),
    ("T04", "answerable", "en", "testing", "How do you mark a test as an expected failure?", PY, "expectedFailure", "With the expectedFailure decorator"),
    ("T05", "answerable", "en", "testing", "How do you skip a test conditionally?", PY, "skipIf", "With skipIf or skipUnless"),
    ("T06", "answerable", "en", "testing", "What is a subtest used for?", PY, "subTest", "To distinguish test iterations without stopping the whole test"),
    ("T07", "answerable", "en", "testing", "What assertion compares two values for equality?", PY, "assertEqual", "assertEqual"),
    ("T08", "answerable", "en", "testing", "What was the unittest framework originally inspired by?", PY, "originally inspired by JUnit", "JUnit"),
    ("T09", "answerable", "en", "testing", "How are command-line options passed to a test run?", PY, "Command-Line Interface", "Through the command-line interface"),
    ("T10", "answerable", "en", "testing", "What is the basic example section about?", PY, "Basic example", "A basic example of using unittest"),
    ("T11", "answerable", "en", "testing", "How is old test code reused?", PY, "Re-using old test code", "There is a section on re-using old test code"),
    ("T12", "answerable", "en", "testing", "What runs after each test method?", PY, "tearDown", "tearDown"),
    ("T13", "answerable", "en", "testing", "What module allows loading tests explicitly?", PY, "TestLoader", "TestLoader"),
    ("T14", "answerable", "en", "testing", "How are failing tests distinguished from errors in unittest?", PY, "expected failures", "Failures and errors are distinguished, with expected failures handled separately"),
    # --- SQLite SELECT (database) ---
    ("D01", "answerable", "en", "database", "How do you limit the number of rows returned by a SELECT?", SQLITE, "LIMIT", "With the LIMIT clause"),
    ("D02", "answerable", "en", "database", "How do you skip rows before returning results?", SQLITE, "OFFSET", "With OFFSET"),
    ("D03", "answerable", "en", "database", "How do you combine rows from two tables in a SELECT?", SQLITE, "JOIN", "With a JOIN clause"),
    ("D04", "answerable", "en", "database", "How do you filter grouped rows?", SQLITE, "HAVING", "With the HAVING clause"),
    ("D05", "answerable", "en", "database", "How do you remove duplicate rows from a result?", SQLITE, "DISTINCT", "With DISTINCT"),
    ("D06", "answerable", "en", "database", "How do you sort the result of a SELECT?", SQLITE, "ORDER BY", "With ORDER BY"),
    ("D07", "answerable", "en", "database", "What does a compound SELECT do?", SQLITE, "compound SELECT", "It combines multiple SELECT statements with UNION, INTERSECT or EXCEPT"),
    ("D08", "answerable", "en", "database", "What clause introduces a common table expression?", SQLITE, "WITH clause", "The WITH clause"),
    ("D09", "answerable", "en", "database", "What are aggregate functions used for in SELECT?", SQLITE, "aggregate", "To compute a single result from a set of rows"),
    ("D10", "answerable", "en", "database", "How are subqueries used in a SELECT statement?", SQLITE, "subquery", "As part of the SELECT statement to compute values or sets"),
    ("D11", "answerable", "en", "database", "What is the general form of a SELECT statement?", SQLITE, "SELECT", "A SELECT statement with a result column list, FROM and optional clauses"),
    ("D12", "answerable", "en", "database", "How do you combine two result sets keeping only distinct rows?", SQLITE, "UNION", "UNION combines result sets and removes duplicates"),
    # --- PostgreSQL index types (database) ---
    ("P01", "answerable", "en", "database", "How do you create an index on a column in PostgreSQL?", PG, "CREATE INDEX", "CREATE INDEX test1_id_index ON test1 (id)"),
    ("P02", "answerable", "en", "database", "What does the system have to do when there is no index?", PG, "scan the entire", "It scans the entire table"),
    ("P03", "answerable", "en", "database", "When can an index be used in a WHERE clause?", PG, "indexable", "When the clause compares an indexed column with an indexable operator"),
    ("P04", "answerable", "en", "database", "What command should be run regularly so the planner can decide well?", PG, "ANALYZE", "ANALYZE"),
    ("P05", "answerable", "en", "database", "What does a database index resemble in a non-fiction book?", PG, "alphabetic index", "An alphabetic index of frequently looked up terms"),
    # --- RFC 9110 (networking) ---
    ("N01", "answerable", "en", "networking", "Which HTTP methods are defined as safe?", RFC, "safe", "Methods that do not change state, such as GET and HEAD"),
    ("N02", "answerable", "en", "networking", "What does idempotent mean for HTTP methods?", RFC, "idempotent", "Repeating the request has the same effect as one request"),
    ("N03", "answerable", "en", "networking", "Which method asks for the selected representation of a resource?", RFC, "GET", "GET"),
    ("N04", "answerable", "en", "networking", "Which method is identical to GET but without a body?", RFC, "HEAD", "HEAD"),
    ("N05", "answerable", "en", "networking", "What does a status code communicate?", RFC, "status code", "The result of the request"),
    ("N06", "answerable", "en", "networking", "How are conditional requests made?", RFC, "conditional", "Using validators such as ETag in a conditional header"),
    ("N07", "answerable", "en", "networking", "What is an ETag used for?", RFC, "ETag", "As a validator for conditional requests"),
    ("N08", "answerable", "en", "networking", "How can a client request only part of a representation?", RFC, "range", "With range requests"),
    ("N09", "answerable", "en", "networking", "What does cacheable mean for a response?", RFC, "cacheable", "The response may be stored and reused"),
    ("N10", "answerable", "en", "networking", "Which method replaces the target resource with the request content?", RFC, "PUT", "PUT"),
    ("N11", "answerable", "en", "networking", "Which method removes the target resource?", RFC, "DELETE", "DELETE"),
    ("N12", "answerable", "en", "networking", "What is the role of the Content-Type header?", RFC, "Content-Type", "It describes the media type of the content"),
    # --- Arabic versions of the same facts (cross-lingual probe) ---
    ("A01", "answerable", "ar", "graphics", "إيه الأخطاء اللي ممكن تطلع من صفحة WebGL سليمة؟", MDN, "OUT_OF_MEMORY", "OUT_OF_MEMORY و CONTEXT_LOST_WEBGL"),
    ("A02", "answerable", "ar", "graphics", "إزاي أخصص ذاكرة الفيديو في WebGL؟", MDN, "Budget VRAM conservatively", "بتخصيص متحفظ للذاكرة"),
    ("A03", "answerable", "ar", "testing", "إزاي أكتشف الاختبارات من سطر الأوامر في unittest؟", PY, "Test Discovery", "باستخدام discover"),
    ("A04", "answerable", "ar", "testing", "إيه اللي بيشتغل قبل كل اختبار؟", PY, "setUp", "setUp"),
    ("A05", "answerable", "ar", "database", "إزاي أحدد عدد الصفوف الراجعة من SELECT؟", SQLITE, "LIMIT", "بـ LIMIT"),
    ("A06", "answerable", "ar", "database", "إزاي أرتّب نتيجة الاستعلام؟", SQLITE, "ORDER BY", "بـ ORDER BY"),
    ("A07", "answerable", "ar", "database", "إزاي أعمل فهرس على عمود في جدول؟", PG, "CREATE INDEX", "بجملة CREATE INDEX"),
    ("A08", "answerable", "ar", "networking", "إيه معنى idempotent في HTTP؟", RFC, "idempotent", "تكرار الطلب له نفس الأثر"),
    ("A09", "answerable", "ar", "networking", "إيه وظيفة ETag؟", RFC, "ETag", "مدقق للطلبات الشرطية"),
    ("A10", "answerable", "ar", "networking", "إزاي أطلب جزء من التمثيل؟", RFC, "range", "بطلبات النطاق"),
    # --- unanswerable: not in the corpus ---
    ("U01", "unanswerable", "en", "general", "What is the recommended tire pressure for a 2019 Toyota Corolla?", "", "", "not in corpus"),
    ("U02", "unanswerable", "en", "general", "How many floors does the Burj Khalifa have?", "", "", "not in corpus"),
    ("U03", "unanswerable", "en", "general", "What is the boiling point of mercury at 2 atmospheres?", "", "", "not in corpus"),
    ("U04", "unanswerable", "en", "general", "Who won the 2018 World Cup final?", "", "", "not in corpus"),
    ("U05", "unanswerable", "en", "general", "What is the capital city of Mongolia?", "", "", "not in corpus"),
    ("U06", "unanswerable", "en", "general", "How do you bake sourdough bread at home?", "", "", "not in corpus"),
    ("U07", "unanswerable", "ar", "general", "إيه أفضل وقت لزراعة الطماطم في مصر؟", "", "", "not in corpus"),
    ("U08", "unanswerable", "ar", "general", "كام سعر تذكرة المترو في القاهرة؟", "", "", "not in corpus"),
    ("U09", "unanswerable", "en", "general", "What is the airspeed velocity of an unladen swallow?", "", "", "not in corpus"),
    ("U10", "unanswerable", "en", "general", "How do I reset the BIOS on an ASUS laptop?", "", "", "not in corpus"),
    ("U11", "unanswerable", "ar", "general", "إزاي أغير زيت الموتور بنفسي؟", "", "", "not in corpus"),
    ("U12", "unanswerable", "en", "general", "What is the population of Reykjavik in 2026?", "", "", "not in corpus"),
    # --- lexical traps: same words, different meaning ---
    ("X01", "trap", "en", "database", "What SQL statement builds an index for faster lookups?", PG, "CREATE INDEX", "CREATE INDEX, a database statement not a book index"),
    ("X02", "trap", "en", "testing", "What does automatic test discovery mean in unittest?", PY, "Test Discovery", "unittest discovery, not discovering data sources"),
    ("X03", "trap", "en", "networking", "What does the HEAD method return for a cached resource?", RFC, "HEAD", "HTTP HEAD semantics, not HTML head element"),
    ("X04", "trap", "en", "database", "How does the planner use an indexable operator in a WHERE clause?", PG, "indexable", "Index usage in query planning"),
    ("X05", "trap", "en", "graphics", "What does a render pass cost in memory?", MDN, "memory", "WebGL memory guidance, not render pass cost"),
    ("X06", "trap", "en", "testing", "How do you mock a network call in a unit test?", PY, "mock", "unittest mocking, not HTTP mocks"),
    ("X07", "trap", "en", "database", "What is the difference between UNION and UNION ALL?", SQLITE, "UNION", "SQL set operations, not labour unions"),
    ("X08", "trap", "en", "networking", "What does a 404 status mean for a missing resource?", RFC, "404", "HTTP status semantics"),
    ("X09", "trap", "ar", "database", "إزاي أعمل فهرس على عمود نصي؟", PG, "index", "فهرس قاعدة بيانات لا فهرس كتاب"),
    ("X10", "trap", "ar", "testing", "إيه الفرق بين الخطأ والفشل في الاختبار؟", PY, "expected failures", "اختبارات لا أخطاء لغوية"),
    ("X11", "trap", "en", "graphics", "How do you select a texture unit when binding?", MDN, "texture", "WebGL texture binding, not CSS selection"),
    ("X12", "trap", "en", "networking", "What is a safe method in HTTP and is GET one?", RFC, "safe", "HTTP safe methods"),
]



EXTRA = [
    ("E01", "answerable", "en", "database", "How do you return only the first ten rows of a query?", SQLITE, "LIMIT", "LIMIT 10"),
    ("E02", "answerable", "en", "database", "What clause filters rows before grouping?", SQLITE, "WHERE", "WHERE"),
    ("E03", "answerable", "en", "database", "Can a SELECT statement have more than one result column?", SQLITE, "result column", "Yes, a result column list"),
    ("E04", "answerable", "en", "networking", "What does a server send in response to a request?", RFC, "response", "A response with a status code and headers"),
    ("E05", "answerable", "en", "networking", "How are field names compared in HTTP headers?", RFC, "case-insensitive", "Field names are case-insensitive"),
    ("E06", "answerable", "en", "networking", "What is a representation in HTTP?", RFC, "representation", "The data that reflects the state of a resource"),
    ("E07", "answerable", "en", "networking", "What does the 500 status class indicate?", RFC, "500", "A server error"),
    ("E08", "answerable", "en", "networking", "What does the 200 status indicate?", RFC, "200", "Success"),
    ("E09", "answerable", "en", "testing", "How do you run a single test method from the command line?", PY, "python -m unittest", "By naming the module and test"),
    ("E10", "answerable", "en", "testing", "What is a test suite?", PY, "TestSuite", "A collection of test cases"),
    ("E11", "answerable", "en", "graphics", "Should WebGL errors be ignored in production?", MDN, "errors", "No, they should be addressed and eliminated"),
    ("E12", "answerable", "en", "graphics", "What does the guide say about quality in WebGL?", MDN, "Improve quality", "There is a section on improving quality"),
    ("E13", "answerable", "ar", "database", "إزاي أمنع تكرار الصفوف في النتيجة؟", SQLITE, "DISTINCT", "بـ DISTINCT"),
    ("E14", "answerable", "ar", "database", "إزاي أجمع جدولين في استعلام واحد؟", SQLITE, "JOIN", "بـ JOIN"),
    ("E15", "answerable", "ar", "testing", "إيه اللي بيشتغل مرة واحدة قبل كل الاختبارات في الكلاس؟", PY, "setUpClass", "setUpClass"),
]
ITEMS = ITEMS + EXTRA

def write_set() -> int:
    rows = []
    for item in ITEMS:
        rows.append({
            "id": item[0], "type": item[1], "lang": item[2], "specialty": item[3],
            "question": item[4], "gold_url": item[5], "gold_anchor": item[6],
            "reference_answer": item[7],
        })
    SET_FILE.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
                        encoding="utf-8")
    return len(rows)


def load_set() -> list[dict]:
    if not SET_FILE.exists():
        return []
    with open(SET_FILE, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]
