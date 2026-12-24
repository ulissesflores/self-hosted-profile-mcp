<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/banner-he-dark.svg">
  <img alt="self-hosted-profile-mcp: הפרופיל שלך, מוגש לאפליקציות ה-AI שלך. רק הסעיפים שסימנת." src="assets/brand/banner-he-light.svg" width="100%">
</picture>

**ספרו לכל בינה מלאכותית מי אתם פעם אחת. החליטו, אפליקציה אחר אפליקציה וסעיף אחר סעיף, מה כל אחת רשאית לקרוא.**

[English](README.md) · [Português (Brasil)](README.pt-BR.md) · [Español](README.es.md) · [Italiano](README.it.md) · **עברית**

[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25531596-0f766e)](https://doi.org/10.5281/zenodo.25531596)
![רישיון: MIT](https://img.shields.io/badge/license-MIT-0f766e)
![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-0f766e)
![בדיקות: 432](https://img.shields.io/badge/tests-432-0f766e)
![שרת MCP](https://img.shields.io/badge/MCP-server-0f766e)
![FastMCP 4.2.9](https://img.shields.io/badge/FastMCP-4.2.9-0f766e)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/18493/badge)](https://www.bestpractices.dev/projects/18493)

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
  <img alt="0 סעיפים מסומנים כברירת מחדל; 4 כלים, כולם מסוננים לפי ההרשאה של האפליקציה; 4 כתובות חזרה מובנות; 432 בדיקות" src="assets/brand/cards-he-light.svg" width="100%">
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
git clone https://github.com/ulissesflores/self-hosted-profile-mcp.git self-hosted-profile-mcp && cd self-hosted-profile-mcp
uv sync
uv run pytest -q          # 432 passed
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

מצב הבדיקות של הפרויקט מול אחד-עשר האיומים במדריך האבטחה של MCP, לפי קריאת המתחזק ([נתונים](data/threat-matrix.json)):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/figures/threats-en-dark.svg">
  <img alt="אחד-עשר האיומים במדריך האבטחה של MCP מול הפרויקט הזה: המצב של כל אחד ומספר הבדיקות שצוטטו" src="assets/figures/threats-en-light.svg" width="100%">
</picture>

## שלמות

גרסאות ובניות אמורות להיות ניתנות לבדיקה על ידי כל אחד: ראו [docs/verifying.md](docs/verifying.md) לקובץ
ה-checksums, קומיטים חתומים, אישור מקור הבנייה (build attestation) ובדיקת הרישיונות REUSE. הקומיטים ותגיות הגרסה של המתחזק
נחתמים במפתח SSH; קומיטי ה-squash ש-GitHub יוצר במיזוג pull request נושאים את החתימה של GitHub עצמו. כל גרסה נשמרת בארכיון Zenodo תחת ה-DOI הרעיוני
[‎10.5281/zenodo.25531596‎](https://doi.org/10.5281/zenodo.25531596), שמוביל תמיד לגרסה העדכנית ביותר.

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
tests/                432 tests, including the ones that pin FastMCP's hooks and the doc examples
docs/                 pain points, how MCP works, architecture, self-hosting, verifying, adr/
deploy/               systemd unit, nginx snippets, environment file template
examples/             a generic example profile, descriptions, a local sensitive file, an offline demo
assets/               banner, finding cards and demo recordings (generated by code)
```

<div dir="rtl">

## המאמר

מאגר זה הוא חבילת השחזור של Codex Hash Research Report 2026-12, שפורסם בארבע מהדורות, לכל אחת DOI משלה.
אין עדיין מהדורה בעברית; המהדורה האנגלית מופיעה ראשונה:

| מהדורה | DOI | קובץ |
|---|---|---|
| **English** | [‎10.5281/zenodo.25531632‎](https://doi.org/10.5281/zenodo.25531632) | [PDF](docs/paper/paper-final-en.pdf) · [DOCX](docs/paper/paper-final-en.docx) |
| Português (Brasil) | [‎10.5281/zenodo.25531636‎](https://doi.org/10.5281/zenodo.25531636) | [PDF](docs/paper/paper-final.pdf) · [DOCX](docs/paper/paper-final.docx) |
| Español | [‎10.5281/zenodo.25531638‎](https://doi.org/10.5281/zenodo.25531638) | [PDF](docs/paper/paper-final-es.pdf) · [DOCX](docs/paper/paper-final-es.docx) |
| Italiano | [‎10.5281/zenodo.25531641‎](https://doi.org/10.5281/zenodo.25531641) | [PDF](docs/paper/paper-final-it.pdf) · [DOCX](docs/paper/paper-final-it.docx) |

## איך לצטט

צטטו את התוכנה מתוך [CITATION.cff](CITATION.cff); הכפתור "Cite this repository" של GitHub קורא את אותו קובץ.

</div>

```bibtex
@software{self_hosted_profile_mcp,
  author  = {Flores, Carlos Ulisses},
  title   = {self-hosted-profile-mcp: a personal MCP server with per-application, per-section consent},
  version = {1.1.0},
  year    = {2026},
  doi     = {10.5281/zenodo.25531596},
  url     = {https://github.com/ulissesflores/self-hosted-profile-mcp}
}
```

<div dir="rtl">

## איך לתרום

התחילו במדריך התרומה ([English](CONTRIBUTING.md) · [Português (Brasil)](docs/community/CONTRIBUTING.pt-BR.md) · [Español](docs/community/CONTRIBUTING.es.md) · [Italiano](docs/community/CONTRIBUTING.it.md) · [עברית](docs/community/CONTRIBUTING.he.md)): הכנת הסביבה, בדיקות קודם, ההבטחות ששינוי חייב לשמור והבדיקות ש-pull request
מריץ. issues משתמשים בטפסים שב-`.github/ISSUE_TEMPLATE/`, ו-pull requests בתבנית שב-`.github/`. ההשתתפות כפופה לקוד ההתנהגות ([English](CODE_OF_CONDUCT.md) · [Português (Brasil)](docs/community/CODE_OF_CONDUCT.pt-BR.md) · [Español](docs/community/CODE_OF_CONDUCT.es.md) · [Italiano](docs/community/CODE_OF_CONDUCT.it.md) · [עברית](docs/community/CODE_OF_CONDUCT.he.md)).
על פגיעויות מדווחים באופן פרטי, כפי שמסביר [SECURITY.md](SECURITY.md).

## רישיון

[MIT](LICENSE) ([למה](docs/adr/0008-mit-license.md)), מלבד קוד ההתנהגות, שהוא הנוסח של Contributor Covenant
והמאמר שבתיקייה `docs/paper/`, שניהם תחת [CC BY 4.0](LICENSES/CC-BY-4.0.txt) (ראו [NOTICE](NOTICE)).

---

**מחבר:** [Ulisses Flores](https://ulissesflores.com) · [דף הדוח באתר](https://ulissesflores.com/he/research/consent-before-login)

<sub>הערת תיקון: גרסה 1.1.0 של הדוח מחליפה את גרסה 1.0.0. סיבת החשיפה היא המימוש, לא הפרוטוקול, ואיום אחד עבר ממכוסה לחלקי. התוצאות שנמדדו בסעיף 4 לא השתנו. מה השתנה ([English](docs/report-changes-1.1.0.md) · [Português (Brasil)](docs/pt-BR/report-changes-1.1.0.md)).</sub>

</div>
