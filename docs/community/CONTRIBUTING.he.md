<!--
SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
SPDX-License-Identifier: MIT
-->

# תרומה לפרויקט

[English](../../CONTRIBUTING.md) · [Português (Brasil)](CONTRIBUTING.pt-BR.md) · [Español](CONTRIBUTING.es.md) · [Italiano](CONTRIBUTING.it.md) · **עברית**

<div dir="rtl">

בכל הבדל בין הגרסאות, הנוסח באנגלית הוא הקובע.

תודה על ההתעניינות. זהו פרויקט קטן עם מטרה צרה: הפרופיל של אדם אחד, המוגש בבטחה ליישומי בינה מלאכותית.
קל לקבל שינויים ששומרים על קטנות הפרויקט ועל נכונות ההבטחות שב-README.

## הכנת הסביבה

</div>

```bash
git clone https://github.com/ulissesflores/self-hosted-profile-mcp.git && cd self-hosted-profile-mcp
uv sync
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run interrogate .      # לכל מודול, מחלקה ופונקציה יש docstring (בסגנון numpy)
```

<div dir="rtl">

הדרישות היחידות הן Git,‏ Python 3.13 ו-[uv](https://docs.astral.sh/uv/). הבדיקות אינן זקוקות לרשת או לחשבון GitHub.

## לפני שפותחים pull request

1. **קודם בדיקות.** שינוי התנהגות מגיע עם בדיקה שנכשלת בלעדיו. כל מה שנוגע במסנן, בתהליך ההסכמה או בלוח הבקרה דורש בדיקה למקרה של סירוב, ולא רק למקרה של אישור.
2. **שמרו על ההבטחות.** סירוב כברירת מחדל, חשבון אחד לפי מזהה מספרי, אפס תוכן ביומן הגישה, וקטע שנדחה שנראה כאילו אינו קיים. אם שינוי מחליש אחת מהן, הוא דורש ADR בתיקייה `docs/adr/` שמסביר מדוע.
3. **בלי חלקים נעים חדשים בלי שימוש שני.** העדיפו את הספרייה הסטנדרטית ואת מה שכבר נמצא בתלויות.
4. **בלי מידע אישי.** השתמשו בשמות בדויים, בכתובות `example.com` ובקטעי הדוגמה הגנריים. בדיקה (`tests/test_privacy.py`) סורקת את המאגר בחיפוש אחר דליפות נפוצות.
5. **קבצים שנוצרים אוטומטית.** הבאנר, כרטיסי הממצאים והתרשימים נוצרים בקוד (`assets/brand/make_brand.py`, `docs/assets/make_diagrams.py`). ערכו את המחולל, הריצו אותו ועשו commit לתוצאה; המספרים שבתמונות נבדקים בבדיקות.
6. **Docstrings.** לכל מודול, מחלקה, מתודה ופונקציה, כולל בבדיקות, יש docstring בסגנון numpy עם שורת סיכום אחת בלשון ציווי. ה-CI מריץ את `ruff` (קבוצת הכללים `D`) ואת `interrogate` ב-100%.
7. **תיעוד קודם באנגלית.** התרגומים נמצאים ב-`README.<lang>.md` וחייבים לכלול את אותם מספרים ואת אותם קטעים כמו ה-README באנגלית.

## שינוי גרסת FastMCP

FastMCP מקובעת במכוון ([ADR 0007](../adr/0007-pinned-fastmcp-private-attributes.md)). כדי לעדכן אותה: שנו את הגרסה המקובעת ב-`pyproject.toml`, הריצו `uv lock`, הריצו את כל סדרת הבדיקות וקראו כל כשל לפני שמתקנים אותו; כשל עשוי להעיד ש-hook שינה את צורתו.

## Commits

כותרת קצרה בלשון ציווי (כ-50 תווים), וגוף ההודעה רק כשהסיבה אינה מובנת מאליה. אם אפשר, חתמו על ה-commits (ראו [docs/verifying.md](../verifying.md)).

## אבטחה

אל תפתחו issues פומביים על פגיעויות; ראו [SECURITY.md](../../SECURITY.md).

ההשתתפות כפופה ל[קוד ההתנהגות](CODE_OF_CONDUCT.he.md).

</div>
