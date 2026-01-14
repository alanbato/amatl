# Language Negotiation

This guide explains how to serve multilingual content using Amatl's language negotiation feature.

## How It Works

1. Client sends preferred languages (e.g., `fr,en`)
2. Server looks for language-specific file variants
3. Best matching variant is served
4. Falls back to default if no match found

## File Naming Convention

Create language variants by adding language codes before the extension:

```
document.scroll          # Default (no language)
document.en.scroll       # English
document.fr.scroll       # French
document.es.scroll       # Spanish
document.de.scroll       # German
document.ja.scroll       # Japanese
```

The pattern is: `<name>.<language-code>.<extension>`

## Setting Up Language Variants

### Step 1: Create Default Content

```bash
mkdir -p public
echo "# Welcome" > public/index.scroll
```

### Step 2: Add Language Variants

Create `public/index.en.scroll`:

```markdown
# Welcome

Welcome to my site!
```

Create `public/index.fr.scroll`:

```markdown
# Bienvenue

Bienvenue sur mon site!
```

Create `public/index.es.scroll`:

```markdown
# Bienvenido

¡Bienvenido a mi sitio!
```

### Step 3: Configure Default Language

In `server.toml`:

```toml
[content]
default_language = "en"
```

Or via CLI:

```bash
amatl serve ./public --language en
```

## Client Language Preferences

### Via CLI

```bash
# Prefer French, fall back to English
amatl get scroll://example.net/ --languages fr,en

# Prefer Spanish
amatl get scroll://example.net/ --languages es

# Use BCP47 tags with region
amatl get scroll://example.net/ --languages en-US,en-GB,en
```

### Via Python

```python
from amatl import ScrollClient

async with ScrollClient(languages=["fr", "en"]) as client:
    response = await client.get("scroll://example.net/")
```

## Language Resolution

The server resolves language variants in this order:

1. **Exact match**: `fr` matches `document.fr.scroll`
2. **Base language**: `fr-CA` matches `document.fr.scroll`
3. **Default language**: Falls back to `default_language` setting
4. **No language**: Falls back to `document.scroll`

### Example Resolution

Request with languages `fr-CA,en`:

| File exists? | Selected |
|--------------|----------|
| `doc.fr-CA.scroll` | `doc.fr-CA.scroll` |
| `doc.fr.scroll` | `doc.fr.scroll` |
| `doc.en.scroll` | `doc.en.scroll` |
| `doc.scroll` | `doc.scroll` |

## BCP47 Language Tags

Amatl supports standard BCP47 language tags:

| Tag | Description |
|-----|-------------|
| `en` | English |
| `en-US` | English (United States) |
| `en-GB` | English (United Kingdom) |
| `fr` | French |
| `fr-CA` | French (Canada) |
| `zh-Hans` | Chinese (Simplified) |
| `zh-Hant` | Chinese (Traditional) |

### In Request Headers

Language preferences appear in the Scroll request:

```
scroll://example.net/ fr-CA,fr,en
```

## Directory Structure Example

A complete multilingual site structure:

```
public/
├── index.scroll           # Fallback
├── index.en.scroll        # English
├── index.fr.scroll        # French
├── index.es.scroll        # Spanish
├── about/
│   ├── index.scroll
│   ├── index.en.scroll
│   └── index.fr.scroll
└── contact/
    ├── index.scroll
    └── index.en.scroll
```

## Programmatic Language Handling

### Access Request Languages

```python
from amatl.server import RequestHandler, RequestContext
from amatl.protocol import ScrollRequest, ScrollResponse

async def my_handler(
    request: ScrollRequest,
    context: RequestContext
) -> ScrollResponse:
    # Access client's language preferences
    for lang in request.languages:
        print(f"Language: {lang.language}")
        print(f"Region: {lang.region}")
        print(f"Tag: {lang.tag}")

    # Return response based on language
    ...
```

### Custom Language Resolution

```python
from amatl.server import LanguageNegotiator

negotiator = LanguageNegotiator(default_language="en")

# Find best matching file
candidates = [
    "article.fr.scroll",
    "article.en.scroll",
    "article.scroll",
]

client_languages = ["fr-CA", "en"]
best_match = negotiator.select_best(candidates, client_languages)
```

## Best Practices

1. **Always provide a fallback** - Include files without language codes
2. **Use consistent naming** - Stick to one language code format
3. **Consider regions** - `en-US` vs `en-GB` for regional differences
4. **Set a default** - Configure `default_language` explicitly
5. **Test with different preferences** - Verify resolution works correctly

## Troubleshooting

### Content Not Found in Expected Language

1. Check file naming matches exactly: `file.fr.scroll` not `file.french.scroll`
2. Verify the language code is valid BCP47
3. Check the request includes the language: `amatl get -v ...`

### Wrong Language Served

1. Check language preference order (first = highest priority)
2. Verify file exists for preferred language
3. Check default language setting

## See Also

- [Configure Server](configure-server.md) - Server configuration options
- [Protocol Reference](../reference/api/protocol.md) - Request format details
