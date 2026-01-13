from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ProvisionStatus(str, Enum):
    IN_FORCE = "in_force"
    REVOKED = "revoked"
    VETOED = "vetoed"


class LawReference(BaseModel):
    """Reference to another law (for modifications, revocations, etc.)"""
    law: str = Field(..., description="Law identifier, e.g., 'Lei nº 9.528'")
    year: Optional[int] = Field(None, description="Year of the law")
    article: Optional[str] = Field(None, description="Specific article reference")
    url: Optional[str] = Field(None, description="URL to the referenced law")


class LawMeta(BaseModel):
    """Metadata about the parsed law"""
    law_id: str = Field(..., description="Normalized ID, e.g., 'lei-8213-1991'")
    law_type: str = Field(..., description="Type: lei, decreto, medida-provisoria, etc.")
    number: str = Field(..., description="Law number, e.g., '8.213'")
    year: int = Field(..., description="Year of the law")
    title: str = Field(..., description="Full title as in the document")
    description: Optional[str] = Field(None, description="Ementa/description of the law")
    source_url: Optional[str] = Field(None, description="Original URL")
    parsed_at: datetime = Field(default_factory=datetime.utcnow)
    encoding_original: str = Field(default="windows-1252")


class Provision(BaseModel):
    """A single provision (article, paragraph, item, etc.)"""
    id: str = Field(..., description="Normalized ID from anchor, e.g., 'art3p5'")
    anchor: Optional[str] = Field(None, description="Original anchor name")
    type: str = Field(..., description="titulo, capitulo, secao, artigo, paragrafo, inciso, alinea")
    hierarchy: list[str] = Field(default_factory=list, description="Full path: ['TÍTULO I', 'Art. 3º', '§ 5º']")
    text: str = Field(..., description="The provision text (cleaned)")
    status: ProvisionStatus = Field(default=ProvisionStatus.IN_FORCE)
    revoked_by: Optional[LawReference] = Field(None)
    added_by: Optional[LawReference] = Field(None)
    modified_by: Optional[LawReference] = Field(None)
    see_also: list[LawReference] = Field(default_factory=list, description="Vide references")
    is_historical: bool = Field(default=False, description="True if this is an old version, superseded by another")


class ParsedLaw(BaseModel):
    """Complete parsed law structure"""
    meta: LawMeta
    provisions: list[Provision] = Field(default_factory=list)


class TestedLaw(BaseModel):
    """Entry in the tested laws registry"""
    law_id: str
    name: str
    url: str
    tested_at: str
    tested_by: str = Field(default="unknown")
    status: str = Field(default="working")
    notes: Optional[str] = None


class TestedLawsRegistry(BaseModel):
    """Registry of laws that have been tested with this parser"""
    tested: list[TestedLaw] = Field(default_factory=list)
    known_issues: list[str] = Field(default_factory=list)
