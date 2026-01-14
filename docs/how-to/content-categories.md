# Content Categories

This guide explains how to classify content using UDC (Universal Decimal Classification) category codes.

## What Are Content Categories?

Scroll protocol uses UDC-based status codes to classify successful responses:

| Status | Category | Description |
|--------|----------|-------------|
| 20 | General | Generalities, computer science, information |
| 21 | Philosophy | Philosophy, psychology |
| 22 | Religion | Religion, theology |
| 23 | Social Sciences | Social sciences, statistics, politics |
| 24 | (Reserved) | Currently unused |
| 25 | Natural Sciences | Mathematics, natural sciences |
| 26 | Technology | Technology, medicine, engineering |
| 27 | Arts | Arts, recreation, entertainment |
| 28 | Literature | Literature, linguistics |
| 29 | History | History, geography, biography |

## Configuring Categories

### Via TOML Configuration

Map URL patterns to category numbers:

```toml
[categories]
"/science/**" = 5       # Natural Sciences (25)
"/tech/**" = 6          # Technology (26)
"/arts/**" = 7          # Arts (27)
"/literature/**" = 8    # Literature (28)
"/history/**" = 9       # History (29)
"/philosophy/**" = 1    # Philosophy (21)
"/religion/**" = 2      # Religion (22)
"/social/**" = 3        # Social Sciences (23)
```

The category value (0-9) is added to 20 to form the status code.

### Via Python

```python
from amatl.server import ServerConfig, CategoryRule

config = ServerConfig(
    hostname="localhost",
    document_root=Path("./public"),
    category_rules=[
        CategoryRule(pattern="/science/**", category_value=5),
        CategoryRule(pattern="/tech/**", category_value=6),
        CategoryRule(pattern="/arts/**", category_value=7),
    ],
)
```

## Pattern Matching

Category rules use glob-style patterns:

| Pattern | Matches |
|---------|---------|
| `/science/**` | `/science/`, `/science/physics/`, `/science/bio/intro.scroll` |
| `/tech/*.scroll` | `/tech/intro.scroll`, `/tech/guide.scroll` |
| `/arts/music/*` | `/arts/music/jazz`, `/arts/music/classical` |
| `/doc-*.scroll` | `/doc-1.scroll`, `/doc-intro.scroll` |

## Priority and Fallback

Rules are evaluated in order. The first matching rule wins:

```toml
[categories]
# More specific patterns first
"/science/physics/**" = 5
"/science/computing/**" = 0  # Generalities (computers)
"/science/**" = 5            # Fallback for other science

# Default (if no pattern matches)
"/**" = 0                    # General content
```

## Default Content Catalog

Amatl includes a default content catalog with common patterns:

```python
from amatl.server import ContentCatalog

# Create with defaults
catalog = ContentCatalog.with_defaults()

# Defaults include patterns like:
# - File extension-based detection
# - Common directory patterns
```

## Programmatic Category Assignment

### Using ContentCatalog

```python
from amatl.server import ContentCatalog, CategoryRule

# Create catalog
catalog = ContentCatalog()

# Add rules
catalog.add_rule(CategoryRule("/science/**", 5))
catalog.add_rule(CategoryRule("/arts/**", 7))

# Categorize a path
category = catalog.categorize("/science/physics/quantum.scroll")
print(f"Category: {category}")  # 5 (Natural Sciences)
```

### Custom Handler with Categories

```python
from amatl.server import StaticFileHandler, ContentCatalog
from pathlib import Path

# Create catalog with rules
catalog = ContentCatalog.with_defaults()
catalog.add_rule(CategoryRule("/papers/**", 5))

# Create handler with catalog
handler = StaticFileHandler(
    document_root=Path("./public"),
    default_language="en",
    catalog=catalog,
)
```

## Response Status Codes

When a request is successful, the status code reflects the category:

```bash
# Request science content
amatl get -v scroll://example.net/science/physics/

# Response shows:
# Status: 25 (Natural Sciences)
```

## Directory Structure Example

Organize content by category:

```
public/
├── index.scroll              # General (20)
├── science/
│   ├── index.scroll          # Natural Sciences (25)
│   └── physics/
│       └── quantum.scroll    # Natural Sciences (25)
├── tech/
│   ├── index.scroll          # Technology (26)
│   └── programming/
│       └── python.scroll     # Technology (26)
├── arts/
│   └── music/
│       └── jazz.scroll       # Arts (27)
└── history/
    └── ancient/
        └── rome.scroll       # History (29)
```

With configuration:

```toml
[categories]
"/science/**" = 5
"/tech/**" = 6
"/arts/**" = 7
"/history/**" = 9
```

## Best Practices

1. **Use meaningful categories** - Match content to appropriate UDC classes
2. **Be consistent** - Apply the same category to related content
3. **Order rules carefully** - More specific patterns before general ones
4. **Provide defaults** - Use `/**` as a catch-all for uncategorized content
5. **Document your scheme** - Keep a reference of your category mappings

## Why Use Categories?

Content categories enable:

- **Content filtering** - Clients can filter by category
- **Search optimization** - Better content discovery
- **Analytics** - Understand content distribution
- **Access control** - Different permissions by category

## See Also

- [Status Codes Reference](../reference/status-codes.md) - Complete status code list
- [Configure Server](configure-server.md) - Server configuration
- [Scroll Protocol](../explanation/scroll-protocol.md) - Protocol details
