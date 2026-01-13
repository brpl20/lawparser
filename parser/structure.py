import re
from typing import Optional
from dataclasses import dataclass


@dataclass
class ProvisionType:
    """Parsed provision type and identifier."""
    type: str  # titulo, capitulo, secao, artigo, paragrafo, inciso, alinea
    number: Optional[str]  # The number/identifier
    display: str  # Human-readable display, e.g., "Art. 3º"


# Hierarchy levels (lower number = higher in hierarchy)
HIERARCHY_ORDER = {
    "titulo": 1,
    "capitulo": 2,
    "secao": 3,
    "subsecao": 4,
    "artigo": 5,
    "paragrafo": 6,
    "inciso": 7,
    "alinea": 8,
    "item": 9,
}


def normalize_anchor(anchor: str) -> str:
    """Normalize anchor to URL-safe ID."""
    if not anchor:
        return ""

    # Replace special characters
    normalized = anchor.lower()
    normalized = normalized.replace("§", "p")
    normalized = normalized.replace("º", "")
    normalized = normalized.replace("°", "")
    normalized = normalized.replace("-", "")
    normalized = normalized.replace(".", "")
    normalized = normalized.replace(" ", "")

    # Remove trailing dots used for versioning (art11va., art11va.., etc)
    normalized = re.sub(r"\.+$", "", normalized)

    return normalized


def parse_provision_type(text: str, anchor: Optional[str] = None) -> Optional[ProvisionType]:
    """Parse provision type from text or anchor."""
    text_upper = text.upper().strip()

    # TÍTULO
    if text_upper.startswith("TÍTULO"):
        match = re.match(r"TÍTULO\s+([IVXLC]+)", text_upper)
        num = match.group(1) if match else ""
        return ProvisionType("titulo", num, f"TÍTULO {num}")

    # CAPÍTULO
    if text_upper.startswith("CAPÍTULO") or text_upper.startswith("CAPITULO"):
        match = re.match(r"CAP[ÍI]TULO\s+([IVXLC]+)", text_upper)
        num = match.group(1) if match else ""
        return ProvisionType("capitulo", num, f"CAPÍTULO {num}")

    # Seção
    if text_upper.startswith("SEÇÃO") or text_upper.startswith("SECAO"):
        match = re.match(r"SE[ÇC][ÃA]O\s+([IVXLC]+)", text_upper)
        num = match.group(1) if match else ""
        return ProvisionType("secao", num, f"Seção {num}")

    # Subseção
    if text_upper.startswith("SUBSEÇÃO") or text_upper.startswith("SUBSECAO"):
        match = re.match(r"SUBSE[ÇC][ÃA]O\s+([IVXLC]+)", text_upper)
        num = match.group(1) if match else ""
        return ProvisionType("subsecao", num, f"Subseção {num}")

    # Artigo (Art. X)
    art_match = re.match(r"Art\.?\s*(\d+)", text, re.IGNORECASE)
    if art_match:
        num = art_match.group(1)
        return ProvisionType("artigo", num, f"Art. {num}")

    # Parágrafo (§ X)
    para_match = re.match(r"§\s*(\d+)", text)
    if para_match:
        num = para_match.group(1)
        return ProvisionType("paragrafo", num, f"§ {num}º")

    # Parágrafo único
    if re.match(r"Parágrafo\s+único", text, re.IGNORECASE):
        return ProvisionType("paragrafo", "unico", "Parágrafo único")

    # Inciso (Roman numerals)
    inciso_match = re.match(r"^([IVXLC]+)\s*[-–—]", text)
    if inciso_match:
        num = inciso_match.group(1)
        return ProvisionType("inciso", num, num)

    # Alínea (lowercase letter followed by parenthesis)
    alinea_match = re.match(r"^([a-z])\)", text)
    if alinea_match:
        letter = alinea_match.group(1)
        return ProvisionType("alinea", letter, f"{letter})")

    # Numbered item (1., 2., etc) under alínea
    item_match = re.match(r"^(\d+)\.", text)
    if item_match:
        num = item_match.group(1)
        return ProvisionType("item", num, f"{num}.")

    # Try to infer from anchor
    if anchor:
        anchor_lower = anchor.lower()

        # art11p8vi -> artigo 11, parágrafo 8, inciso vi
        if anchor_lower.startswith("art"):
            # Check for paragraph
            para_match = re.search(r"[§p](\d+|unico)", anchor_lower)
            if para_match:
                num = para_match.group(1)
                return ProvisionType("paragrafo", num, f"§ {num}º" if num != "unico" else "Parágrafo único")

            # Check for inciso (roman numerals after art number)
            inciso_match = re.search(r"art\d+([ivxlc]+)(?![a-z])", anchor_lower)
            if inciso_match:
                num = inciso_match.group(1).upper()
                return ProvisionType("inciso", num, num)

            # Check for alínea
            alinea_match = re.search(r"art\d+[ivxlc]*([a-z])(?:\.|$)", anchor_lower)
            if alinea_match:
                letter = alinea_match.group(1)
                return ProvisionType("alinea", letter, f"{letter})")

            # Default to artigo
            art_match = re.match(r"art(\d+)", anchor_lower)
            if art_match:
                return ProvisionType("artigo", art_match.group(1), f"Art. {art_match.group(1)}")

    return None


def extract_structure(anchor: Optional[str], text: str) -> dict:
    """
    Extract structure information from provision.

    Returns dict with:
        - id: normalized ID
        - type: provision type
        - hierarchy_part: the display string for this level
    """
    ptype = parse_provision_type(text, anchor)

    return {
        "id": normalize_anchor(anchor) if anchor else "",
        "type": ptype.type if ptype else "unknown",
        "type_number": ptype.number if ptype else None,
        "hierarchy_part": ptype.display if ptype else "",
        "hierarchy_order": HIERARCHY_ORDER.get(ptype.type, 99) if ptype else 99,
    }


class HierarchyTracker:
    """Tracks hierarchy as we parse provisions sequentially."""

    def __init__(self):
        self.current_hierarchy = {}  # level -> display string

    def update(self, provision_type: str, display: str) -> list[str]:
        """
        Update hierarchy with new provision and return full path.

        When we encounter a new provision, we clear all levels below it
        and update the current level.
        """
        order = HIERARCHY_ORDER.get(provision_type, 99)

        # Clear all levels at or below this one
        to_remove = [k for k, v in self.current_hierarchy.items()
                     if HIERARCHY_ORDER.get(k, 99) >= order]
        for k in to_remove:
            del self.current_hierarchy[k]

        # Set current level
        self.current_hierarchy[provision_type] = display

        # Build hierarchy path
        sorted_types = sorted(
            self.current_hierarchy.keys(),
            key=lambda x: HIERARCHY_ORDER.get(x, 99)
        )

        return [self.current_hierarchy[t] for t in sorted_types]
