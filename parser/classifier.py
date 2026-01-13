from typing import Optional

from models.law import Provision, ProvisionStatus, LawReference
from .html_parser import RawProvision
from .references import extract_references, clean_text
from .structure import extract_structure, HierarchyTracker, normalize_anchor


def classify_provisions(raw_provisions: list[RawProvision]) -> list[Provision]:
    """
    Classify raw provisions into structured Provision objects.

    This handles:
    - Determining status (in_force, revoked, vetoed)
    - Building hierarchy
    - Extracting references
    - Cleaning text
    """
    provisions = []
    hierarchy_tracker = HierarchyTracker()

    # Track anchors we've seen to detect historical versions
    seen_base_anchors = {}  # base_anchor -> list of full anchors

    # First pass: identify historical versions by duplicate base anchors
    for raw in raw_provisions:
        if raw.anchor:
            base = _get_base_anchor(raw.anchor)
            if base not in seen_base_anchors:
                seen_base_anchors[base] = []
            seen_base_anchors[base].append(raw.anchor)

    # Second pass: classify
    for raw in raw_provisions:
        # Extract references from annotation text
        refs = extract_references(raw.annotation_text)

        # Determine status
        status = _determine_status(raw, refs)

        # Extract structure
        struct = extract_structure(raw.anchor, raw.text)

        # Update hierarchy and get full path
        if struct["type"] != "unknown" and struct["hierarchy_part"]:
            hierarchy = hierarchy_tracker.update(struct["type"], struct["hierarchy_part"])
        else:
            hierarchy = []

        # Check if this is a historical version (superseded by newer version)
        is_historical = False
        if raw.anchor:
            base = _get_base_anchor(raw.anchor)
            versions = seen_base_anchors.get(base, [])
            if len(versions) > 1 and raw.anchor != versions[-1]:
                # This is not the latest version
                is_historical = True

        # Clean the text
        cleaned_text = clean_text(raw.text)

        # Build provision
        provision = Provision(
            id=struct["id"] or normalize_anchor(raw.anchor) if raw.anchor else f"p{len(provisions)}",
            anchor=raw.anchor,
            type=struct["type"],
            hierarchy=hierarchy,
            text=cleaned_text,
            status=status,
            revoked_by=refs["revogado"],
            added_by=refs["incluido"],
            modified_by=refs["redacao"],
            see_also=refs["vide"],
            is_historical=is_historical or (status == ProvisionStatus.REVOKED),
        )

        provisions.append(provision)

    return provisions


def _get_base_anchor(anchor: str) -> str:
    """Get base anchor without version suffixes (trailing dots)."""
    return anchor.rstrip(".")


def _determine_status(raw: RawProvision, refs: dict) -> ProvisionStatus:
    """
    Determine the status of a provision.

    Priority:
    1. If VETADO -> vetoed
    2. If revogado reference exists -> revoked
    3. If struck through -> revoked
    4. Otherwise -> in_force
    """
    # Check for veto
    if refs["vetado"]:
        return ProvisionStatus.VETOED

    # Check for explicit revocation reference
    if refs["revogado"]:
        return ProvisionStatus.REVOKED

    # Check for strikethrough
    if raw.is_struck:
        return ProvisionStatus.REVOKED

    return ProvisionStatus.IN_FORCE
