import re
from pathlib import Path
from typing import Optional
from dataclasses import dataclass

from bs4 import BeautifulSoup, Tag, NavigableString


@dataclass
class RawProvision:
    """Raw provision extracted from HTML before classification."""
    anchor: Optional[str]
    text: str
    is_struck: bool
    html_element: Tag
    annotation_text: str  # The full text including annotations


def parse_html(file_path: Path, encoding: str = "windows-1252") -> tuple[BeautifulSoup, list[RawProvision]]:
    """
    Parse HTML file and extract raw provisions.

    Returns:
        tuple of (soup, list of RawProvision)
    """
    with open(file_path, "r", encoding=encoding, errors="replace") as f:
        content = f.read()

    soup = BeautifulSoup(content, "lxml")
    provisions = _extract_provisions(soup)

    return soup, provisions


def _is_struck(element: Tag) -> bool:
    """Check if element or its parents have strikethrough styling."""
    current = element

    while current:
        if isinstance(current, Tag):
            # Check for <strike> tag
            if current.name == "strike":
                return True
            if current.name == "s":
                return True

            # Check for style attribute
            style = current.get("style", "")
            if "line-through" in style:
                return True

            # Check for text-decoration in class (less common)
            cls = current.get("class", [])
            if isinstance(cls, list):
                cls = " ".join(cls)
            if "strike" in cls.lower():
                return True

        current = current.parent

    return False


def _get_anchor(element: Tag) -> Optional[str]:
    """Extract anchor name from element or nearby anchors."""
    # Check for anchor within the element
    anchor = element.find("a", attrs={"name": True})
    if anchor:
        return anchor.get("name")

    # Check if element itself has a name
    if element.name == "a" and element.get("name"):
        return element.get("name")

    # Check previous siblings for anchor
    for sibling in element.previous_siblings:
        if isinstance(sibling, Tag):
            if sibling.name == "a" and sibling.get("name"):
                return sibling.get("name")
            anchor = sibling.find("a", attrs={"name": True})
            if anchor:
                return anchor.get("name")
            break

    return None


def _extract_text(element: Tag) -> str:
    """Extract clean text from element."""
    return element.get_text(separator=" ", strip=True)


def _is_provision_paragraph(element: Tag) -> bool:
    """Check if element is a paragraph containing law provisions."""
    if element.name != "p":
        return False

    text = _extract_text(element)
    if not text or len(text) < 5:
        return False

    # Skip navigation/header elements
    if element.find("img"):
        return False

    # Must have some substantive text
    # Check for article/paragraph markers
    provision_markers = [
        r"Art\.\s*\d",
        r"§\s*\d",
        r"^[IVXLC]+\s*[-–]",  # Roman numerals
        r"^[a-z]\)",  # Letter items
        r"^TÍTULO",
        r"^CAPÍTULO",
        r"^Seção",
        r"^Subseção",
    ]

    for marker in provision_markers:
        if re.search(marker, text, re.IGNORECASE):
            return True

    # Also include paragraphs with anchors that look like article references
    anchor = _get_anchor(element)
    if anchor and re.match(r"art\d+", anchor, re.IGNORECASE):
        return True

    return False


def _extract_provisions(soup: BeautifulSoup) -> list[RawProvision]:
    """Extract all provisions from parsed HTML."""
    provisions = []

    # Find all paragraphs
    for p in soup.find_all("p"):
        if not _is_provision_paragraph(p):
            continue

        # Handle mixed content (struck and non-struck in same paragraph)
        # by checking if the whole paragraph or parts are struck
        full_text = _extract_text(p)
        anchor = _get_anchor(p)

        # Check for strike tags inside paragraph
        strike_elements = p.find_all(["strike", "s"])

        if strike_elements:
            # Paragraph has mixed content
            # Extract struck and non-struck portions separately
            struck_texts = [_extract_text(s) for s in strike_elements]

            # Check if entire paragraph is struck
            non_struck_text = full_text
            for st in struck_texts:
                non_struck_text = non_struck_text.replace(st, "").strip()

            # If mostly struck (>80% of text), mark whole provision as struck
            struck_total = sum(len(t) for t in struck_texts)
            is_mostly_struck = struck_total > len(full_text) * 0.8

            provisions.append(RawProvision(
                anchor=anchor,
                text=full_text,
                is_struck=is_mostly_struck or _is_struck(p),
                html_element=p,
                annotation_text=full_text,
            ))
        else:
            # Simple case - check if paragraph itself is struck
            provisions.append(RawProvision(
                anchor=anchor,
                text=full_text,
                is_struck=_is_struck(p),
                html_element=p,
                annotation_text=full_text,
            ))

    return provisions


def extract_meta_from_soup(soup: BeautifulSoup) -> dict:
    """Extract law metadata from HTML soup."""
    meta = {
        "title": None,
        "description": None,
        "source_url": None,
    }

    # Find title - usually in the first link with LEI/DECRETO etc
    title_link = soup.find("a", href=re.compile(r"legislacao\.planalto"))
    if title_link:
        meta["title"] = _extract_text(title_link)

    # Try to find from <title> tag
    if not meta["title"]:
        title_tag = soup.find("title")
        if title_tag:
            meta["title"] = _extract_text(title_tag)

    # Find description (ementa) - usually in a colored cell
    ementa = soup.find("font", color="#800000")
    if ementa:
        meta["description"] = _extract_text(ementa)

    # Extract source URL from saved comment
    comment = soup.find(string=re.compile(r"saved from url"))
    if comment:
        url_match = re.search(r"url=\((\d+)\)(https?://[^\s]+)", str(comment))
        if url_match:
            meta["source_url"] = url_match.group(2)

    return meta
