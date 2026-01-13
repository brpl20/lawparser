# Brazilian Law Parser

Parses consolidated Brazilian laws from planalto.gov.br into structured JSON with full legislative history (revocations, modifications, additions).

## Features

- Detects **revoked** provisions (`<strike>` tags, `text-decoration: line-through`)
- Extracts **modification history** (Redação dada pela Lei nº X)
- Identifies **revocations** (Revogado pela Lei nº X)
- Tracks **additions** (Incluído pela Lei nº X)
- Handles **vetoed** provisions (VETADO)
- Builds **hierarchical structure** (Título → Capítulo → Seção → Artigo → § → Inciso → Alínea)

## Supported Law Types

| Type | Example |
|------|---------|
| Lei | Lei nº 8.213/1991 |
| Lei Complementar | LC nº 51/1985 |
| Emenda Constitucional | EC nº 103/2019 |
| Constituição | CF/1988 |
| Decreto | Decreto nº X |
| Medida Provisória | MP nº X |

## Installation

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
# Parse a law
python main.py parse <file.html>

# Custom output directory
python main.py parse <file.html> --output ./my-output

# List tested laws
python main.py list-tested
```

## Output Format

```json
{
  "meta": {
    "law_id": "lei-8213-1991",
    "law_type": "lei",
    "number": "8.213",
    "year": 1991,
    "title": "LEI Nº 8.213, DE 24 DE JULHO DE 1991",
    "description": "Dispõe sobre os Planos de Benefícios..."
  },
  "provisions": [
    {
      "id": "art3p5",
      "type": "paragrafo",
      "hierarchy": ["TÍTULO I", "Art. 3", "§ 5º"],
      "text": "As decisões do conselho serão tomadas...",
      "status": "revoked",
      "revoked_by": {"law": "Lei nº 9.528/1997", "year": 1997},
      "is_historical": true
    }
  ]
}
```

## Provision Status

| Status | Meaning |
|--------|---------|
| `in_force` | Currently valid law |
| `revoked` | No longer valid (struck through or explicitly revoked) |
| `vetoed` | Presidential veto, never entered into force |

## Tested Laws

See `tested_laws.json` for the list of laws that have been tested with this parser. Contributors can add new laws and update their compatibility status.

## Project Structure

```
lawparser/
├── parser/
│   ├── html_parser.py    # HTML extraction + strike detection
│   ├── references.py     # Regex for annotations
│   ├── structure.py      # Hierarchy extraction
│   └── classifier.py     # Status determination
├── models/law.py         # Pydantic models
├── main.py               # CLI
├── output/               # Generated JSON files
├── tested_laws.json      # Compatibility registry
└── requirements.txt
```

## License

MIT
