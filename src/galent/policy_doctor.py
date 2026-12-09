"""Static policy auditing helpers: numeric conflict and slot/coverage gap detection."""

from pathlib import Path
import re
import yaml

from . import config

_GRADE_BAND_RE = re.compile(r"grades?\s*(\d)(?:\s*(?:-|to)\s*(\d))?", re.I)
_TIER_RE = re.compile(r"tier\s*(\d)", re.I)
_RUPEE_RE = re.compile(
    r"(?:(?:₹|rs\.?)\s*(\d+(?:,\d+)*(?:\.\d+)?)|(\d+(?:,\d+)*(?:\.\d+)?)\s*(?:rupees?|inr\b))",
    re.I,
)
_SENT_SPLIT_RE = re.compile(r"(?<!\brs)(?<!\.\d)[.!?]\s+", re.I)
_SKIP_PHRASES = ("not reimbursable", "not covered", "example", "percent")


def _iter_policy_files(policy_dir: str | Path) -> list[Path]:
    p = Path(policy_dir)
    if not p.exists():
        raise FileNotFoundError(f"Policy directory not found: {p}")
    return sorted(p.glob("*.md"))


def _extract_rupee_values(text: str) -> list[str]:
    out = []
    for m in _RUPEE_RE.finditer(text):
        raw = m.group(1) or m.group(2)
        out.append(raw.replace(",", ""))
    return out


def _topic_hint(filename: str, heading: str) -> str:
    s = f"{filename} {heading}".lower()
    if any(w in s for w in ("meal", "food", "dinner", "entertainment")):
        return "meal"
    if any(w in s for w in ("hotel", "lodging", "stay")):
        return "lodging"
    if any(w in s for w in ("travel", "cab", "auto", "mileage", "mobile", "roaming")):
        return "travel"
    if any(w in s for w in ("internet", "broadband", "wifi")):
        return "internet"
    if any(w in s for w in ("claim", "receipt", "approval", "exception")):
        return "claims"
    return "general"


def find_numeric_conflicts(
    policy_dir: str | Path,
    fact_sheet_path: str | Path | None = None,
) -> list[dict]:
    """Detect conflicting rupee caps across policy sentences and optional fact sheet."""
    files = _iter_policy_files(policy_dir)
    seen: dict[tuple[str, int, str], list[tuple[str, int, str, str]]] = {}
    full_text_parts = []

    for fpath in files:
        text = fpath.read_text(encoding="utf-8")
        full_text_parts.append(text)
        heading = fpath.stem
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("#"):
                heading = stripped.lstrip("#").strip()
                continue
            for sent in _SENT_SPLIT_RE.split(stripped):
                low = sent.lower()
                if any(neg in low for neg in _SKIP_PHRASES):
                    continue
                grades = _GRADE_BAND_RE.findall(sent)
                tiers = sorted(set(_TIER_RE.findall(sent)))
                rupees = _extract_rupee_values(sent)
                if len(grades) == 1 and tiers and len(rupees) == 1:
                    g_start = int(grades[0][0])
                    g_end = int(grades[0][1] or grades[0][0])
                    if g_start > g_end:
                        g_start, g_end = g_end, g_start
                    topic = _topic_hint(fpath.name, heading)
                    for g in range(g_start, g_end + 1):
                        for t in tiers:
                            seen.setdefault((topic, g, f"tier-{t}"), []).append(
                                (fpath.name, lineno, rupees[0], sent.strip())
                            )

    grouped: dict[tuple[str, str, tuple[tuple[str, int, str, str], ...]], list[int]] = {}
    for (topic, g, t_key), entries in sorted(seen.items()):
        distinct = sorted({e[2] for e in entries})
        if len(distinct) > 1:
            sig = (topic, t_key, tuple(sorted(set(entries))))
            grouped.setdefault(sig, []).append(g)

    conflicts: list[dict] = []
    for (topic, t_key, entries_tup), g_list in grouped.items():
        distinct = sorted({e[2] for e in entries_tup})
        g_list = sorted(set(g_list))
        g_label = (
            f"grade {g_list[0]}"
            if len(g_list) == 1
            else f"grades {g_list[0]}-{g_list[-1]}"
            if g_list == list(range(g_list[0], g_list[-1] + 1))
            else f"grades {','.join(str(x) for x in g_list)}"
        )
        conflicts.append({
            "kind": "cross_policy_conflict",
            "topic": topic,
            "scope": f"{g_label}, {t_key}",
            "values": distinct,
            "occurrences": [
                {"file": e[0], "line": e[1], "value": e[2], "text": e[3]}
                for e in entries_tup
            ],
            "detail": f"Conflicting rupee caps {distinct} for {topic} ({g_label}, {t_key}).",
        })

    if fact_sheet_path is not None:
        fs = yaml.safe_load(Path(fact_sheet_path).read_text(encoding="utf-8"))
        combined = "\n".join(full_text_parts)
        for fact in fs.get("facts", []):
            if fact.get("scope"):
                continue
            val = str(fact["value"])
            if val not in combined:
                conflicts.append({
                    "kind": "missing_fact_value",
                    "topic": fact.get("topic", ""),
                    "fact_id": fact["id"],
                    "values": [val],
                    "detail": f"Fact {fact['id']} expects value {val}, not found in {policy_dir}.",
                })

    return conflicts


def find_gap_patterns(
    policy_dir: str | Path,
    slots_path: str | Path | None = None,
) -> list[dict]:
    """Find missing slot/category coverage or unexpanded markdown tables in policies."""
    files = _iter_policy_files(policy_dir)
    slots_cfg = (
        config.load("slots")
        if slots_path is None
        else yaml.safe_load(Path(slots_path).read_text(encoding="utf-8"))
    )
    categories = slots_cfg.get("categories", {})

    file_texts = {f.name: f.read_text(encoding="utf-8") for f in files}
    combined_lower = "\n".join(file_texts.values()).lower()
    gaps: list[dict] = []

    for cat, spec in categories.items():
        keywords = [kw.lower() for kw in spec.get("keywords", [])]
        matched_files = [
            name for name, txt in file_texts.items()
            if any(kw in txt.lower() for kw in keywords)
        ]
        if not matched_files:
            gaps.append({
                "kind": "missing_category",
                "category": cat,
                "file": None,
                "detail": f"No policy file covers keywords for category '{cat}'.",
            })
            continue

        cat_text = "\n".join(file_texts[n] for n in matched_files).lower()
        requires = spec.get("requires", [])
        if "grade" in requires and not _GRADE_BAND_RE.search(cat_text):
            gaps.append({
                "kind": "missing_grade_rules",
                "category": cat,
                "file": ", ".join(matched_files),
                "detail": f"Category '{cat}' requires grade, but no grade band was found.",
            })
        if "city_tier" in requires:
            missing_tiers = [t for t in ("1", "2", "3") if f"tier {t}" not in cat_text]
            if missing_tiers:
                gaps.append({
                    "kind": "missing_city_tiers",
                    "category": cat,
                    "file": ", ".join(matched_files),
                    "detail": f"Category '{cat}' requires city_tier, missing Tier(s) {missing_tiers}.",
                })

    for name, txt in file_texts.items():
        if re.search(r"^\|.+\|$", txt, re.M):
            gaps.append({
                "kind": "markdown_table_present",
                "category": "formatting",
                "file": name,
                "detail": f"{name} contains a markdown pipe table; prose rules are preferred for small models.",
            })

    if "not covered" not in combined_lower and "not reimbursable" not in combined_lower:
        gaps.append({
            "kind": "missing_exclusions",
            "category": "overview",
            "file": None,
            "detail": "No explicit non-covered/non-reimbursable exclusions found.",
        })

    return gaps
