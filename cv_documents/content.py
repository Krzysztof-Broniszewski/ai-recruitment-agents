"""Merge model-written wording with database facts.

The model chooses records by id and writes descriptions. Names, employers,
historical job titles, dates, levels and links always come from the database.
"""

import calendar
import re
from datetime import date, timedelta

# Section order and Polish names follow the reference CV.
SECTION_NAMES = {
    "pl": {
        "summary": "Profil zawodowy",
        "experience": "Doświadczenie zawodowe",
        "skills": "Umiejętności",
        "technical_skills": "Umiejętności techniczne",
        "projects": "Projekty",
        "additional_experience": "Dodatkowe doświadczenie",
        "education": "Wykształcenie i kursy",
        "languages": "Języki",
    },
    "en": {
        "summary": "Professional Profile",
        "experience": "Work Experience",
        "skills": "Skills",
        "technical_skills": "Technical Skills",
        "projects": "Projects",
        "additional_experience": "Additional Experience",
        "education": "Education and Courses",
        "languages": "Languages",
    },
}
REQUIRED_SECTIONS = ("summary", "experience")
MAX_KEY_SKILLS = 8
# Licences shown under additional experience instead of courses.
LICENCE_TYPES = ("Drone Qualification",)
LINK_FIELDS = (
    ("cv_url", "CV online"),
    ("linkedin_url", "LinkedIn"),
    ("github_url", "GitHub"),
    ("portfolio_url", "Portfolio"),
    ("youtube_url", "YouTube"),
    ("xerj_url", "XERJ"),
)
PROJECT_LINKS = (
    ("github_url", "GitHub"),
    ("demo_url", "Demo"),
    ("portfolio_url", "Portfolio"),
)
LANGUAGE_PL = {"Polish": "Polski", "English": "Angielski"}
WORDS = {
    "pl": {"present": "obecnie", "not_completed": "nieukończone",
           "native": "ojczysty", "valid_until": "ważne do",
           "total": "łącznie {}", "employers": "Firmy",
           "hours": "godzin", "project": "Zobacz projekt",
           "advert": "Zobacz reklamę", "channel": "Zobacz kanał",
           "commercial": "projekt komercyjny", "own": "projekt niekomercyjny"},
    "en": {"present": "present", "not_completed": "not completed",
           "native": "native", "valid_until": "valid until",
           "total": "{} in total", "employers": "Employers",
           "hours": "hours", "project": "View project",
           "advert": "View advert", "channel": "View channel",
           "commercial": "commercial project",
           "own": "non-commercial project"},
}
# Only remarks about the CV itself are banned. Projects may truthfully say
# that something was generated with AI.
FORBIDDEN = re.compile(
    r"\bATS\b|wersja\s+cv|cv\s+version"
    r"|\b(?:cv|życiorys|dokument)\b[^.\n]{0,40}"
    r"\b(?:wygenerowan|przygotowan|stworzon)\w*[^.\n]{0,30}"
    r"\b(?:ai|sztuczn\w*)"
    r"|\b(?:cv|resume|document)\b[^.\n]{0,20}\bgenerated\s+(?:by|with)",
    re.IGNORECASE
)
THEMES = ("reference",)


def _pick(facts: dict, table: str, record_id: int) -> dict:
    if record_id not in facts[table]:
        raise ValueError(
            f"{table}: id {record_id} does not belong to this candidate"
        )
    return facts[table][record_id]


def _text(value, field: str, required: bool = True) -> str:
    value = (value or "").strip()

    if required and not value:
        raise ValueError(f"{field} is required")

    return value


def _texts(values, field: str) -> list[str]:
    return [_text(value, field) for value in (values or [])]


def display_translation(original: str, translated: str) -> str:
    """How a translated database value appears in the CV.

    original is the Polish text from the database, translated is the English
    wording written for this CV. Only the English wording is shown; the
    originals are returned in the tool's report for review.
    """

    return translated


# Database fields that a non-Polish CV may translate, each keyed by record id.
TRANSLATABLE = {
    "job_titles": ("work_experience", "job_title"),
    "institutions": ("education", "institution_name"),
    "fields_of_study": ("education", "field_of_study"),
    "course_names": ("certifications", "certification_name"),
}


def _translations(facts: dict, content: dict, language: str):
    """Return a lookup of display values and the list of what was translated."""

    given = content.get("translations") or {}

    if given and language == "pl":
        raise ValueError("translations are only for a non-Polish CV")

    unknown = set(given) - set(TRANSLATABLE)

    if unknown:
        raise ValueError(f"translations has unknown keys: {sorted(unknown)}")

    values, report = {}, []

    for kind, entries in given.items():
        table, column = TRANSLATABLE[kind]

        for key, text in (entries or {}).items():
            record_id = int(key)
            original = _pick(facts, table, record_id).get(column)

            if not original:
                raise ValueError(f"{kind} {record_id}: nothing to translate")

            translated = _text(text, f"translation {kind} {record_id}")
            values[kind, record_id] = display_translation(original, translated)
            report.append({"field": kind, "id": record_id,
                           "original": original, "translation": translated})

    return values, report


def _date(value, precision: str | None) -> str:
    return value.strftime("%Y" if precision == "year" else "%m.%Y")


def _period(row: dict, words: dict) -> str:
    start = row.get("start_date")
    end = row.get("end_date")

    if not start:
        return end.strftime("%Y") if end else ""

    start_text = _date(start, row.get("start_date_precision"))
    end_text = (
        _date(end, row.get("end_date_precision")) if end else words["present"]
    )
    return f"{start_text}–{end_text}"


def _years(row: dict, words: dict) -> str:
    start, end = row.get("start_date"), row.get("end_date")

    if not start:
        return ""

    return f"{start.year}–{end.year if end else words['present']}"


def _interval(row: dict) -> tuple:
    """First and last day worked, honouring month precision."""

    start, end = row["start_date"], row.get("end_date")

    if end is None:
        raise ValueError("a grouped entry needs end dates")

    precisions = (
        row.get("start_date_precision"), row.get("end_date_precision")
    )

    if "year" in precisions:
        raise ValueError("year precision is too coarse for a total duration")

    if precisions[0] == "month":
        start = start.replace(day=1)

    if precisions[1] == "month":
        end = end.replace(day=calendar.monthrange(end.year, end.month)[1])

    return start, end


def total_months(rows: list[dict]) -> int:
    """Length of the union of employment periods: overlaps count once."""

    days = 0
    covered_until = None

    for start, end in sorted(_interval(row) for row in rows):
        if covered_until is not None:
            start = max(start, covered_until + timedelta(days=1))
        if start <= end:
            days += (end - start).days + 1
            covered_until = end

    return round(days / (365.2425 / 12))


def _duration(months: int, language: str) -> str:
    years, rest = divmod(months, 12)

    if language == "en":
        return f"{years} yrs {rest} mos"

    if years == 1:
        unit = "rok"
    elif years % 10 in (2, 3, 4) and years % 100 not in (12, 13, 14):
        unit = "lata"
    else:
        unit = "lat"

    return f"{years} {unit} i {rest} mies."


def _grouped_experience(
    facts: dict, item: dict, language: str, title: str, bullets: list[str]
) -> dict:
    """Several similar jobs shown once, with employers and total time."""

    ids = item["experience_ids"]

    if len(ids) < 2 or len(set(ids)) != len(ids):
        raise ValueError("experience_ids needs at least two different ids")

    rows = [_pick(facts, "work_experience", i) for i in ids]
    rows.sort(key=lambda row: row["start_date"], reverse=True)
    intervals = [_interval(row) for row in rows]
    first = min(start for start, _ in intervals)
    last = max(end for _, end in intervals)
    total = WORDS[language]["total"].format(
        _duration(total_months(rows), language)
    )

    employers = ", ".join(dict.fromkeys(row["company_name"] for row in rows))

    return {
        "sort": (last, first),
        "title": title,
        "meta": f"{first.year}–{last.year} ({total})",
        "bullets": [*bullets, f"{WORDS[language]['employers']}: {employers}."],
    }


def build_document(facts: dict, content: dict) -> dict:
    language = content.get("language")

    if language not in SECTION_NAMES:
        raise ValueError("language must be 'pl' or 'en'")

    theme = content.get("theme", "reference")

    if theme not in THEMES:
        raise ValueError(f"theme must be one of {THEMES}")

    words = WORDS[language]
    profile = facts["profile"]
    free_texts = []

    def free(value, field, required=True):
        value = _text(value, field, required)
        free_texts.append(value)
        return value

    headline = free(content.get("headline"), "headline")
    summary = free(content.get("summary"), "summary")
    translated, translation_report = _translations(facts, content, language)
    free_texts.extend(item["translation"] for item in translation_report)

    experience = []
    used_ids = []
    for item in content.get("experience") or []:
        bullets = _texts(item.get("bullets"), "experience bullet")
        free_texts.extend(bullets)

        if "experience_ids" in item:
            used_ids.extend(item["experience_ids"])
            title = free(item.get("title"), "grouped experience title")
            experience.append(
                _grouped_experience(facts, item, language, title, bullets)
            )
            continue

        used_ids.append(item["experience_id"])
        row = _pick(facts, "work_experience", item["experience_id"])
        experience.append({
            "sort": (row.get("end_date") or date.max, row["start_date"]),
            "title": translated.get(
                ("job_titles", item["experience_id"]), row["job_title"]
            ),
            "meta": " | ".join(
                x for x in (row["company_name"], _period(row, words)) if x
            ),
            "bullets": bullets,
        })

    if len(set(used_ids)) != len(used_ids):
        raise ValueError("an experience record is used more than once")

    experience.sort(key=lambda entry: entry["sort"], reverse=True)

    skills, technical_skills = [], []
    for group in content.get("skill_groups") or []:
        rows = [_pick(facts, "skills", i) for i in group["skill_ids"]]
        items = [
            f"{row['skill_name']} ({row['proficiency_level']})"
            if group.get("show_levels") and row.get("proficiency_level")
            else row["skill_name"]
            for row in rows
        ]
        title = free(group.get("title"), "skill group title")
        target = technical_skills if group.get("technical") else skills
        target.append(f"{title}: {', '.join(items)}.")

    projects = []
    for number, item in enumerate(content.get("projects") or [], 1):
        row = _pick(facts, "projects", item["project_id"])
        bullets = _texts(item.get("bullets"), "project description")
        free_texts.extend(bullets)
        category = row.get("category") or ""
        label = words["project"]
        links = [row[key] for key, _ in PROJECT_LINKS if row.get(key)]

        if links and "youtube.com" in links[0]:
            label = words["channel"]
        elif "Creative" in category:
            label = words["advert"]

        projects.append({
            "heading": f"{number:02d} | {row['project_name']}"
                       + (f" — {category}" if category else ""),
            "text": " ".join(bullets),
            # One link per project, as in the reference.
            "links": [(label, links[0])] if links else [],
        })

    notes = {
        item["certification_id"]: free(item.get("text"), "certification note")
        for item in content.get("certification_notes") or []
    }
    licences, courses = [], []
    for record_id in content.get("certification_ids") or []:
        row = _pick(facts, "certifications", record_id)

        if row.get("completed") is False:
            raise ValueError(f"certification {record_id} is not completed")

        name = translated.get(
            ("course_names", record_id), row["certification_name"]
        )
        parts = [" — ".join(x for x in (row.get("issuer"), name) if x)]
        is_licence = row.get("certification_type") in LICENCE_TYPES

        if is_licence:
            if row.get("expiration_date"):
                parts.append(
                    f"{words['valid_until']} "
                    f"{row['expiration_date'].strftime('%m.%Y')}"
                )
        else:
            parts.append(_period(row, words))
            if row.get("duration_hours"):
                parts.append(f"{row['duration_hours']} {words['hours']}")

        line = " | ".join(x for x in parts if x)
        if record_id in notes:
            line += f"; {notes[record_id]}"
        (licences if is_licence else courses).append(line)

    for record_id in content.get("education_ids") or []:
        row = _pick(facts, "education", record_id)
        line = " | ".join(
            x for x in (
                translated.get(
                    ("institutions", record_id), row["institution_name"]
                ),
                _years(row, words),
                translated.get(
                    ("fields_of_study", record_id), row.get("field_of_study")
                )
            ) if x
        )
        if row.get("completed") is False:
            line += f" — {words['not_completed']}"
        courses.append(line)

    extra = _texts(
        content.get("additional_experience"), "additional experience item"
    )
    free_texts.extend(extra)

    # All languages are always listed, one per line.
    languages = []
    for row in sorted(
        facts["languages"].values(),
        key=lambda r: (not r.get("is_native"), r["language_name"])
    ):
        name = row["language_name"]
        if language == "pl":
            name = LANGUAGE_PL.get(name, name)
        level = (
            words["native"] if row.get("is_native")
            else row["proficiency_level"]
        )
        languages.append(f"{name} — {level}.")

    if content.get("additional"):
        raise ValueError(
            "there is no 'additional' section; use additional_experience"
        )

    key_ids = content.get("key_skills") or []

    if len(key_ids) > MAX_KEY_SKILLS or len(set(key_ids)) != len(key_ids):
        raise ValueError(
            f"key_skills allows up to {MAX_KEY_SKILLS} different skill ids"
        )

    key_skills = [_pick(facts, "skills", i)["skill_name"] for i in key_ids]
    consent = _text(content.get("consent_clause"), "consent_clause", False)

    hits = [text for text in free_texts if FORBIDDEN.search(text)]
    if hits:
        raise ValueError(f"Forbidden wording in CV text: {hits[0][:80]!r}")

    data = {
        "summary": summary, "experience": experience, "skills": skills,
        "technical_skills": technical_skills, "projects": projects,
        "additional_experience": [*licences, *extra], "education": courses,
        "languages": languages,
    }
    order = content.get("section_order") or list(SECTION_NAMES[language])

    if len(set(order)) != len(order) or not set(order) <= set(data):
        raise ValueError("section_order has unknown or repeated sections")

    missing = [name for name in data if data[name] and name not in order]
    if missing:
        raise ValueError(f"section_order omits filled sections: {missing}")

    empty = [name for name in REQUIRED_SECTIONS if not data[name]]
    if empty:
        raise ValueError(f"Required sections are empty: {empty}")

    if not (skills or technical_skills):
        raise ValueError("at least one skill group is required")

    return {
        "language": language,
        "theme": theme,
        "name": f"{profile['first_name']} {profile['last_name']}",
        "headline": headline,
        "contact": [
            x for x in (
                profile.get("city"), profile.get("phone"), profile.get("email")
            ) if x
        ],
        "email": profile.get("email"),
        "key_skills": key_skills,
        "links": [
            (name, profile[key]) for key, name in LINK_FIELDS
            if profile.get(key)
        ],
        "sections": [
            (key, SECTION_NAMES[language][key], data[key])
            for key in order if data[key]
        ],
        "consent": consent,
        "unverified_numbers": _unverified_numbers(facts, free_texts),
        "translations": translation_report,
    }


def _unverified_numbers(facts: dict, texts: list[str]) -> list[str]:
    """Numbers written by the model that appear nowhere in candidate data."""

    candidate_data = {k: v for k, v in facts.items() if k != "job"}
    known = set(re.findall(r"\d+", str(candidate_data)))
    return sorted(
        {n for text in texts for n in re.findall(r"\d+", text)} - known
    )
