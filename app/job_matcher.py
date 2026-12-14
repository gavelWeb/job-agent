"""Deterministic matching of extracted vacancy facts against the configured profile."""
import re
from pathlib import Path
import yaml
from app.ai.job_parser import PARSER_VERSION
from app.database import DB_PATH, connect

ROOT = Path(__file__).resolve().parent.parent
PROFILE_PATH = ROOT / "config" / "job_profile.yaml"
WEIGHTS = {"role": 30, "skills": 50, "languages": 10, "employment": 5, "experience": 5}
ROLE_ALIASES = {
    "devops engineer": ("devops", "dev ops", "platform engineer", "site reliability", "sre"),
    "linux administrator": ("linux administrator", "linux admin", "linux engineer", "sysadmin"),
    "it support": ("it support", "technical support", "helpdesk", "help desk", "service desk"),
    "it systems administrator": ("systems administrator", "system administrator", "it administrator", "sysadmin"),
    "infrastructure engineer": ("infrastructure engineer", "infrastructure administrator"),
    "cybersecurity": ("cybersecurity", "cyber security", "information security", "security engineer"),
}
SKILL_ALIASES = {
    "linux": ("linux",), "docker": ("docker", "containerisation", "containerization"),
    "kubernetes": ("kubernetes", "k8s"),
    "ci/cd": ("ci/cd", "continuous integration", "continuous delivery", "continuous deployment"),
    "python": ("python",), "bash": ("bash", "shell scripting"),
    "networking": ("networking", "network administration", "tcp/ip", "network protocols"),
    "ansible": ("ansible",),
}
LEVELS = {"beginner": 1, "basic": 1, "a1": 1, "a2": 2, "intermediate": 3,
          "b1": 3, "b2": 4, "advanced": 5, "c1": 5, "fluent": 5,
          "c2": 6, "native": 7, "mother tongue": 7}


def _normalise(value):
    value = str(value or "").casefold().replace("’", "'")
    return re.sub(r"[^a-z0-9+#/]+", " ", value).strip()


def _importance_weight(fact):
    return 2.0 if fact.get("importance") == "must_have" else 1.0


def _weighted_ratio(items):
    if not items:
        return None
    total = sum(weight for _, weight in items)
    return sum(score * weight for score, weight in items) / total


def _role_score(title, target_roles):
    title_text = _normalise(title)
    best = 0.0
    for role in target_roles:
        role_key = _normalise(role)
        for alias in ROLE_ALIASES.get(role_key, (role_key,)):
            alias_text = _normalise(alias)
            if alias_text and alias_text in title_text:
                best = max(best, 100.0)
            elif alias_text:
                tokens = [t for t in alias_text.split() if len(t) > 2]
                if tokens:
                    best = max(best, 75.0 * sum(t in title_text for t in tokens) / len(tokens))
    return best


def _skill_score(facts, profile_skills):
    items = []
    for fact in facts:
        value = _normalise(fact.get("value"))
        if not value:
            continue
        matched = any(
            _normalise(alias) in value
            for skill in profile_skills
            for alias in SKILL_ALIASES.get(_normalise(skill), (_normalise(skill),))
            if alias
        )
        items.append((100.0 if matched else 0.0, _importance_weight(fact)))
    return _weighted_ratio(items), len(items)


def _language_score(facts, profile_languages):
    profile = {_normalise(name): _normalise(level) for name, level in profile_languages.items()}
    items = []
    for fact in facts:
        value = _normalise(fact.get("value"))
        language = next((name for name in profile if name and name in value), None)
        if language is None:
            items.append((0.0, _importance_weight(fact)))
            continue
        required = next((level for token, level in LEVELS.items()
                         if re.search(r"\b" + re.escape(token) + r"\b", value)), None)
        user_level = LEVELS.get(profile[language], 0)
        items.append((100.0 if required is None or user_level >= required else 0.0,
                      _importance_weight(fact)))
    return _weighted_ratio(items), len(items)


def _employment_score(facts, contract_type, working_hours, employment_profile):
    text = _normalise(" ".join(
        [str(f.get("value", "")) for f in facts] +
        [str(contract_type or ""), str(working_hours or "")]
    ))
    if not text:
        return None
    allowed = {_normalise(item) for item in employment_profile.get("types", [])}
    signals = []
    if any(term in text for term in ("full time", "fulltime", "permanent", "indefinite")):
        signals.append("full_time")
    if any(term in text for term in ("fixed term", "fixed-term", "temporary", "contract", "freelance")):
        signals.append("contract")
    if any(term in text for term in ("part time", "part-time")):
        signals.append("part_time")
    if not signals:
        return None

    # A part-time signal must not pass merely because the same vacancy
    # also mentions a permanent or fixed-term contract.
    if not all(_normalise(signal) in allowed for signal in signals):
        return 0.0

    minimum_months = employment_profile.get("minimum_duration_months")
    duration = re.search(r"(\d+)\s*months?", text)
    if minimum_months and duration and int(duration.group(1)) < int(minimum_months):
        return 0.0

    return 100.0


def _experience_score(facts, profile):
    years_available = profile.get("experience_years")
    if years_available is None:
        return None
    items = []
    for fact in facts:
        if fact.get("category") == "experience":
            match = re.search(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)",
                              str(fact.get("value", "")).casefold())
            if match:
                items.append((100.0 if float(years_available) >= float(match.group(1)) else 0.0,
                              _importance_weight(fact)))
    return _weighted_ratio(items)


def match_job(job, facts, profile):
    components = {"role": _role_score(job.get("title"), profile.get("target_roles", []))}
    technical = [f for f in facts if f.get("category") == "technical_skill"]
    languages = [f for f in facts if f.get("category") == "language"]
    contracts = [f for f in facts if f.get("category") == "contract"]
    experience = [f for f in facts if f.get("category") == "experience"]
    skill_score, skill_count = _skill_score(technical, profile.get("skills", []))
    if skill_score is not None:
        components["skills"] = skill_score
    language_score, language_count = _language_score(languages, profile.get("languages", {}))
    if language_score is not None:
        components["languages"] = language_score
    employment_score = _employment_score(
        contracts, job.get("contract_type"), job.get("working_hours"), profile.get("employment", {})
    )
    if employment_score is not None:
        components["employment"] = employment_score
    experience_score = _experience_score(experience, profile)
    if experience_score is not None:
        components["experience"] = experience_score

    active_weight = sum(WEIGHTS[key] for key in components)
    total_weight = sum(WEIGHTS.values())
    score = sum(
        components.get(key, 0.0) * weight
        for key, weight in WEIGHTS.items()
    ) / total_weight

    details = [
        f"{key.title()} {components.get(key, 0.0) * weight / 100:.1f}/{weight} points"
        for key, weight in WEIGHTS.items()
    ]
    if not skill_count:
        details.append("No extracted technical-skill facts")
    if not language_count:
        details.append("No explicit language requirements extracted")
    details.append(f"Evidence coverage {active_weight} of 100 scoring points")
    details.append("Commute not verified: confirm one direct train or bus from Mersch")
    category = "Limited data" if active_weight < 50 else (
        "Excellent" if score >= 80 else "Good" if score >= 65 else
        "Partial" if score >= 45 else "Low"
    )
    return round(score, 1), category, "; ".join(details)


def load_profile(profile_path=PROFILE_PATH):
    with Path(profile_path).open(encoding="utf-8") as file:
        data = yaml.safe_load(file) or {}
    profile = data.get("profile")
    if not isinstance(profile, dict):
        raise ValueError("Profile YAML must contain a 'profile' mapping")
    return profile


def run_matching(db_path=DB_PATH, profile_path=PROFILE_PATH):
    profile = load_profile(profile_path)
    processed = pending = failed = 0
    with connect(db_path) as conn:
        jobs = conn.execute("""
            SELECT id, title, contract_type, working_hours
            FROM jobs
            WHERE description IS NOT NULL AND TRIM(description) != ''
            ORDER BY id
        """).fetchall()
        for row in jobs:
            job = dict(row)
            run = conn.execute("""
                SELECT status FROM parser_runs
                WHERE job_id = ? AND parser_version = ?
                ORDER BY id DESC LIMIT 1
            """, (job["id"], PARSER_VERSION)).fetchone()
            if run is None or run["status"] != "success":
                status = "Analysis failed" if run and run["status"] == "error" else "Pending analysis"
                conn.execute("""
                    UPDATE jobs SET match_score = NULL, match_category = ?, match_notes = ?
                    WHERE id = ?
                """, (status, status + "; no current-version successful extraction.", job["id"]))
                pending += 1
                failed += int(status == "Analysis failed")
                continue
            facts = [dict(f) for f in conn.execute("""
                SELECT category, value, importance, confidence
                FROM job_facts WHERE job_id = ? ORDER BY id
            """, (job["id"],)).fetchall()]
            score, category, notes = match_job(job, facts, profile)
            conn.execute("""
                UPDATE jobs SET match_score = ?, match_category = ?, match_notes = ?
                WHERE id = ?
            """, (score, category, notes, job["id"]))
            processed += 1
    result = {"processed": processed, "pending": pending, "failed": failed, "total": len(jobs)}
    print(f"Profile matching: {processed} scored, {pending} awaiting analysis ({failed} failed), {len(jobs)} total")
    return result
