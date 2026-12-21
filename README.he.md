<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/banner-he-dark.svg">
  <img alt="self-hosted-profile-mcp: הפרופיל שלך, מוגש לאפליקציות ה-AI שלך. רק הסעיפים שסימנת." src="assets/brand/banner-he-light.svg" width="100%">
</picture>

**ספרו לכל בינה מלאכותית מי אתם פעם אחת. החליטו, אפליקציה אחר אפליקציה וסעיף אחר סעיף, מה כל אחת רשאית לקרוא.**

[English](README.md) · [Português (Brasil)](README.pt-BR.md) · [Español](README.es.md) · [Italiano](README.it.md) · **עברית**

![רישיון: MIT](https://img.shields.io/badge/license-MIT-0f766e)
![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-0f766e)
![בדיקות: 370](https://img.shields.io/badge/tests-370-0f766e)
![שרת MCP](https://img.shields.io/badge/MCP-server-0f766e)
![FastMCP 4.2.9](https://img.shields.io/badge/FastMCP-4.2.9-0f766e)

</div>

<div dir="rtl">

> [!IMPORTANT]
> **מה זה.** שרת קטן שאתם מארחים בעצמכם. הוא מפרסם את הפרופיל האישי שלכם (קובץ Markdown אחד לכל סעיף)
> לאפליקציות בינה מלאכותית באמצעות [Model Context Protocol](docs/how-mcp-works.md). נכנסים עם חשבון GitHub
> יחיד, וכשאפליקציה מתחברת מוצג מסך עם תיבת סימון לכל סעיף, **כולן לא מסומנות**. האפליקציה קוראת רק את מה
> שסימנתם. אפשר לשנות זאת או לנתק את האפליקציה בכל רגע, וכל קריאה נרשמת בלי התוכן שלה.

</div>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/cards-he-dark.svg">
  <img alt="0 סעיפים מסומנים כברירת מחדל; 4 כלים, כולם מסוננים לפי ההרשאה של האפליקציה; 4 כתובות חזרה מובנות; 370 בדיקות" src="assets/brand/cards-he-light.svg" width="100%">
</picture>

<div dir="rtl">

## למה זה קיים: שש בעיות, והרכיב שפותר כל אחת

| הבעיה | מה פותר אותה |
|---|---|
| אתם חוזרים ומספרים מי אתם לכל בינה מלאכותית | פרופיל אחד, כתובת אחת; כל אפליקציית MCP קוראת אותו |
| שיתוף הוא הכול או כלום | מסך הסכמה לכל אפליקציה, עם תיבת סימון לכל סעיף |
| אפליקציית צד שלישי רואה מה שלא אמורה | הרשאה שנבדקת בכל קריאה; סעיף שנדחה נראה כמו סעיף שאינו קיים |
| אין דרך לנתק אפליקציה | ביטול בלוח הבקרה; הקריאה הבאה נכשלת |
| אתם לא יודעים מי קרא מה | יומן גישה: אפליקציה, סעיף, שעה, אף פעם לא התוכן |
| מידע רגיש מגיע אל מחוץ למחשב שלכם | MCP מקומי בשבילו; הוא לעולם לא נכנס לתיקייה המאורחת |

לכל שורה יש הסבר ארוך יותר, הקוד והבדיקה שמוכיחה אותה ב-[docs/pain-points.md](docs/pain-points.md)
(התיעוד באנגלית).

## ראו את זה עובד

</div>

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/demo/consent-filter-dark.gif">
  <img alt="הקלטת מסוף: שתי אפליקציות עם הרשאות שונות מציגות וקוראות סעיפים שונים; סעיף שנדחה עונה 'unknown section'; היומן מציג שמות בלבד" src="assets/demo/consent-filter-light.gif" width="760">
</picture>
</p>

<div dir="rtl">

שתי אפליקציות, פרופיל אחד. אפליקציית ההערות קיבלה שני סעיפים; סוכן הקוד קיבל שלושה. סעיף שהאפליקציה לא קיבלה
מקבל בדיוק את אותה תשובה כמו סעיף שאינו קיים.

## התחלה מהירה (בלי שרת)

</div>

```bash
git clone https://github.com/YOUR-ACCOUNT/self-hosted-profile-mcp.git self-hosted-profile-mcp && cd self-hosted-profile-mcp
uv sync
uv run pytest -q          # 370 passed
uv run python examples/demo.py
```

<div dir="rtl">

ההדגמה למעלה היא הפקודה האחרונה. כדי להריץ באמת על הדומיין שלכם, עקבו אחר
[מדריך האירוח העצמי](docs/self-hosting.md): OAuth App ב-GitHub, קובץ סביבה, systemd, nginx, כניסה ראשונה,
וחיבור של claude.ai, ChatGPT או Claude Code.

## איך זה עובד

</div>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/login-flow-dark.svg">
  <img alt="מהלך ההתחברות ביניכם, אפליקציית ה-AI, השרת הזה ו-GitHub, בשמונה שלבים" src="docs/assets/login-flow-light.svg" width="100%">
</picture>

<div dir="rtl">

אם MCP חדש לכם, התחילו ב-[איך MCP עובד](docs/how-mcp-works.md) (וגם כ[עמוד אינטראקטיבי](docs/how-mcp-works.html)):
פרוטוקול, API, שרת ולקוח, שרת בן שמונה שורות שאפשר להריץ, הודעות ה-JSON וההתחברות שלמעלה צעד אחר צעד. התכנון
ב-[docs/architecture.md](docs/architecture.md) ולכל החלטה יש רשומה ב-[docs/adr](docs/adr/README.md).

## בקצרה

| | |
|---|---|
| כלים | `list_sections`, `read_section`, `read_profile`, `propose_fact` (ניתן לכיבוי) |
| התחברות | OAuth של GitHub, מוגבל ל**חשבון אחד לפי מזהה מספרי** |
| הסכמה | לפי אפליקציה ולפי סעיף, חסום כברירת מחדל, ניתן לשינוי אחר כך |
| כתובות חזרה | רשימה סגורה (claude.ai, ChatGPT, loopback); הבעלים מאשר אחרות בלוח הבקרה |
| לוח בקרה | אפליקציות, סעיפים, ביטול, כתובות מאושרות, יומן גישה; התחברות משלו, CSRF, CSP מחמירה |
| מידע רגיש | MCP מקומי דרך stdio, פקודת פענוח חיצונית אופציונלית |
| טכנולוגיה | Python 3.13, ‏[FastMCP](https://gofastmcp.com) נעול על 4.2.9, ללא מסד נתונים |
| הגדרות | משתני סביבה <code dir="ltr">PROFILE_*</code> ([רשימה](docs/self-hosting.md#4-configure-the-environment)) |

## מה נטען ומה לא

| נטען (ונבדק) | לא נטען |
|---|---|
| רק חשבון ה-GitHub שהוגדר מקבל טוקן או פותח את לוח הבקרה | שאפליקציה שקיבלה סעיף לא יכולה להעתיק את מה שקראה |
| אפליקציה קוראת רק את הסעיפים שסומנו לה, בכל קריאה | הגנה מפני מארח שנפרץ או קובץ סביבה שדלף |
| ביטול או עריכה של הרשאה חלים מהקריאה הבאה | כמה משתמשים, קבוצות או תפקידים: אדם אחד, פרופיל אחד |
| יומן הגישה לעולם לא שומר תוכן | יומן ביקורת חסין לשינויים: היומן מוגבל ושם האפליקציה מוצהר על ידה |
| כתובות חזרה מחוץ לרשימה הסגורה נדחות עד שמאשרים אותן | שה-framework שעליו נשען הפרויקט לא ישתנה: הוא נעול והעוגנים שלו נעולים בבדיקות ([ADR 0007](docs/adr/0007-pinned-fastmcp-private-attributes.md)) |

## שלמות

גרסאות ובניות אמורות להיות ניתנות לבדיקה על ידי כל אחד: ראו [docs/verifying.md](docs/verifying.md) לקובץ
ה-checksums, קומיטים חתומים, אימות בנייה ובדיקת הרישיונות REUSE. הקומיטים נחתמים במפתח SSH; גם התגיות
יחתמו כשיהיה release (עדיין אין).

</div>

```bash
uv run pytest -q                 # the suite, including the privacy and number guards
uvx --from "reuse[charset-normalizer]" reuse lint   # every file carries a license
```

<div dir="rtl">

## מבנה המאגר

</div>

```text
src/profile_mcp/      the server (core, grants, redirects, panel, consent screen, local MCP)
tests/                370 tests, including the ones that pin FastMCP's hooks and the doc examples
docs/                 pain points, how MCP works, architecture, self-hosting, verifying, adr/
deploy/               systemd unit, nginx snippets, environment file template
examples/             a generic example profile, descriptions, a local sensitive file, an offline demo
assets/               banner, finding cards and demo recordings (generated by code)
```

<div dir="rtl">

## תרומה, אבטחה, רישיון

[CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) (דווחו על פגיעויות באופן פרטי) ·
[MIT](LICENSE) ([למה](docs/adr/0008-mit-license.md)).

</div>
