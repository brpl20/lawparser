import re
from typing import Optional
from models.law import LawReference


# Patterns for extracting law references from annotation text
PATTERNS = {
    "redacao": re.compile(
        r"\(Reda[çc][ãa]o\s+dada\s+pel[ao]\s+"
        r"(Lei(?:\s+Complementar)?|Decreto(?:-Lei)?|Medida\s+Provis[óo]ria|Emenda\s+Constitucional)"
        r"\s+n[º°o]?\s*([\d\.]+)"
        r"(?:,?\s*de\s*(\d{1,2})?\.?(\d{1,2})?\.?(\d{2,4}))?"
        r"(?:\s*#?(art\d+[^\)]*))?\)",
        re.IGNORECASE
    ),
    "revogado": re.compile(
        r"\(Revogad[oa]\s+pel[ao]\s+"
        r"(Lei(?:\s+Complementar)?|Decreto(?:-Lei)?|Medida\s+Provis[óo]ria|Emenda\s+Constitucional)"
        r"\s+n[º°o]?\s*([\d\.]+)"
        r"(?:,?\s*de\s*(\d{1,2})?\.?(\d{1,2})?\.?(\d{2,4}))?"
        r"(?:\s*#?(art\d+[^\)]*))?\)",
        re.IGNORECASE
    ),
    "incluido": re.compile(
        r"\(Inclu[íi]d[oa]\s+pel[ao]\s+"
        r"(Lei(?:\s+Complementar)?|Decreto(?:-Lei)?|Medida\s+Provis[óo]ria|Emenda\s+Constitucional)"
        r"\s+n[º°o]?\s*([\d\.]+)"
        r"(?:,?\s*de\s*(\d{1,2})?\.?(\d{1,2})?\.?(\d{2,4}))?"
        r"(?:\s*#?(art\d+[^\)]*))?\)",
        re.IGNORECASE
    ),
    "vide": re.compile(
        r"\(Vide\s+"
        r"(Lei(?:\s+Complementar)?|Decreto(?:-Lei)?|Medida\s+Provis[óo]ria|ADI(?:N)?|Emenda\s+Constitucional)"
        r"\s+n[º°o]?\s*([\d\.]+)"
        r"(?:,?\s*de\s*(\d{1,2})?\.?(\d{1,2})?\.?(\d{2,4}))?\)",
        re.IGNORECASE
    ),
    "vetado": re.compile(r"\(VETADO\)", re.IGNORECASE),
}


def _parse_year(day: Optional[str], month: Optional[str], year_str: Optional[str]) -> Optional[int]:
    """Parse year from various formats."""
    if not year_str:
        return None
    year = int(year_str)
    if year < 100:
        year = 1900 + year if year > 50 else 2000 + year
    return year


def _build_law_reference(
    law_type: str,
    number: str,
    day: Optional[str],
    month: Optional[str],
    year_str: Optional[str],
    article: Optional[str] = None
) -> LawReference:
    """Build a LawReference from parsed components."""
    year = _parse_year(day, month, year_str)
    law_name = f"{law_type} nº {number}"
    if year:
        law_name += f"/{year}"

    return LawReference(
        law=law_name,
        year=year,
        article=article.strip() if article else None,
    )


def extract_references(text: str) -> dict:
    """
    Extract all law references from annotation text.

    Returns dict with keys: redacao, revogado, incluido, vide, vetado
    Each value is either a LawReference, list of LawReference, or bool (for vetado).
    """
    result = {
        "redacao": None,
        "revogado": None,
        "incluido": None,
        "vide": [],
        "vetado": False,
    }

    # Check for VETADO
    if PATTERNS["vetado"].search(text):
        result["vetado"] = True

    # Extract redação (modification)
    match = PATTERNS["redacao"].search(text)
    if match:
        result["redacao"] = _build_law_reference(
            match.group(1), match.group(2),
            match.group(3), match.group(4), match.group(5),
            match.group(6) if len(match.groups()) > 5 else None
        )

    # Extract revogado (revocation)
    match = PATTERNS["revogado"].search(text)
    if match:
        result["revogado"] = _build_law_reference(
            match.group(1), match.group(2),
            match.group(3), match.group(4), match.group(5),
            match.group(6) if len(match.groups()) > 5 else None
        )

    # Extract incluído (addition)
    match = PATTERNS["incluido"].search(text)
    if match:
        result["incluido"] = _build_law_reference(
            match.group(1), match.group(2),
            match.group(3), match.group(4), match.group(5),
            match.group(6) if len(match.groups()) > 5 else None
        )

    # Extract vide references (can be multiple)
    for match in PATTERNS["vide"].finditer(text):
        ref = _build_law_reference(
            match.group(1), match.group(2),
            match.group(3), match.group(4), match.group(5)
        )
        result["vide"].append(ref)

    return result


def clean_text(text: str) -> str:
    """Remove annotation markers from text, keeping only the substantive content."""
    # Remove all annotation patterns
    cleaned = text
    for pattern in PATTERNS.values():
        cleaned = pattern.sub("", cleaned)

    # Clean up whitespace
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = re.sub(r"\s*\.\s*$", ".", cleaned)

    return cleaned.strip()
