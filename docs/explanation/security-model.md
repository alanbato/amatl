# Security Model

This article explains Amatl's security model, focusing on TOFU certificate verification and TLS configuration.

## Overview

Amatl's security is built on:

1. **Mandatory TLS** - All connections encrypted
2. **TOFU verification** - Trust-On-First-Use for certificates
3. **Minimal attack surface** - Simple protocol, limited features

## TLS Configuration

### Server TLS

Servers use TLS with these defaults:

- **Protocol**: TLS 1.2 minimum
- **Certificates**: Required (auto-generated if not provided)
- **Client certificates**: Optional, supported for authentication

```python
# TLS context creation
context = create_server_context(
    certfile=str(config.cert_path),
    keyfile=str(config.key_path),
)
```

### Client TLS

Clients use TLS with manual verification:

- **Protocol**: TLS 1.2 minimum
- **Verification**: TOFU-based (not CA-based)
- **Hostname checking**: Manual via TOFU

```python
# Client TLS context
context = create_client_context(
    verify_mode=ssl.CERT_NONE,  # We verify manually
    check_hostname=False,
)
```

## TOFU (Trust-On-First-Use)

### What is TOFU?

TOFU is an alternative to CA-based certificate verification:

1. **First connection**: Certificate is trusted and stored
2. **Subsequent connections**: Certificate must match stored version
3. **Certificate change**: Connection rejected, user must re-verify

### Why TOFU?

**Advantages:**

- No reliance on certificate authorities
- Works with self-signed certificates
- Detects certificate changes (potential MITM)
- User controls trust decisions

**Disadvantages:**

- First connection is vulnerable (TOFU gap)
- Requires certificate change handling
- User must understand trust model

### TOFU Flow

```
First Connection:
┌────────┐                    ┌────────┐
│ Client │───TLS handshake───▶│ Server │
└────────┘                    └────────┘
    │                             │
    │◀──────Certificate───────────│
    │
    ▼
┌─────────────────┐
│ No stored cert  │
│ auto_trust=True │
│ → Store & trust │
└─────────────────┘

Subsequent Connection:
┌────────┐                    ┌────────┐
│ Client │───TLS handshake───▶│ Server │
└────────┘                    └────────┘
    │                             │
    │◀──────Certificate───────────│
    │
    ▼
┌─────────────────┐
│ Compare with    │
│ stored cert     │──Match───▶ Proceed
│                 │──Mismatch─▶ Reject
└─────────────────┘
```

### TOFU Database

Certificates are stored in SQLite:

```
~/.amatl/tofu.db
```

Schema (conceptual):

```sql
CREATE TABLE hosts (
    hostname TEXT,
    port INTEGER,
    fingerprint TEXT,
    first_seen TIMESTAMP,
    last_seen TIMESTAMP,
    PRIMARY KEY (hostname, port)
);
```

### Certificate Fingerprints

Certificates are identified by SHA-256 fingerprint:

```
sha256:a1b2c3d4e5f6...
```

This provides:

- Collision resistance
- Compact representation
- Easy comparison

## Handling Certificate Changes

### Detection

When a certificate changes, Amatl raises `CertificateMismatchError`:

```python
except CertificateMismatchError as e:
    print(f"Certificate changed for {e.hostname}")
    print(f"Expected: {e.expected_fingerprint}")
    print(f"Received: {e.received_fingerprint}")
```

### Response Options

1. **Investigate**: Contact server operator
2. **Accept**: Trust the new certificate
3. **Reject**: Don't connect to this server

### Trusting New Certificate

```bash
# Via CLI
amatl tofu trust example.net

# Programmatically
db.trust(hostname, port, new_certificate)
```

## Auto-Generated Certificates

### Server Certificates

When no certificate is provided, Amatl generates one:

```python
cert_pem, key_pem = generate_self_signed_cert(
    hostname=hostname,
    organization="Amatl Server",
    valid_days=365,
)
```

Stored in:

```
~/.amatl/certs/<hostname>.crt
~/.amatl/certs/<hostname>.key
```

### Security Implications

Self-signed certificates are fine for:

- Development
- Testing
- Personal servers

For production, consider:

- Let's Encrypt certificates
- Certificates from a CA your users trust
- Pinned certificates for known clients

## Threat Model

### What TOFU Protects Against

- **Certificate changes** after initial trust
- **MITM attacks** after first connection
- **Rogue servers** impersonating trusted ones

### What TOFU Doesn't Protect Against

- **MITM on first connection** (TOFU gap)
- **Compromised private keys**
- **Malicious server operators**

### Mitigations

For the TOFU gap:

1. **Pre-shared trust**: Import known fingerprints
2. **Out-of-band verification**: Check fingerprint via other channel
3. **Trust on secure network**: First connection on trusted network

```bash
# Import pre-trusted hosts
amatl tofu import trusted-hosts.toml
```

## Best Practices

### For Server Operators

1. **Use proper certificates** in production
2. **Announce certificate changes** in advance
3. **Keep private keys secure**
4. **Monitor for unauthorized connections**

### For Users

1. **Verify first connections** on trusted networks
2. **Investigate certificate changes** before accepting
3. **Export trust database** for backup
4. **Use `--no-trust`** for sensitive connections

### For Developers

1. **Don't disable TOFU** in production code
2. **Handle certificate errors** gracefully
3. **Log certificate events** for auditing
4. **Consider pre-seeding** trust databases

## Client Certificate Authentication

Scroll supports optional client certificates:

### Server Configuration

```python
# Server accepts but doesn't require client certs
context = create_server_context(
    certfile=cert_path,
    keyfile=key_path,
    verify_mode=ssl.CERT_OPTIONAL,
)
```

### Request Context

Client certificate info is available in `RequestContext`:

```python
async def handler(request, context):
    if context.client_cert_fingerprint:
        # Client provided a certificate
        user = lookup_user(context.client_cert_fingerprint)
```

### Status Codes

Certificate-related status codes:

| Code | Meaning |
|------|---------|
| 60 | Certificate required |
| 61 | Certificate not authorized |
| 62 | Certificate invalid |

## See Also

- [Manage Certificates](../how-to/manage-certificates.md) - Practical certificate management
- [Architecture](architecture.md) - How components fit together
- [CLI Reference](../reference/cli.md) - TOFU commands
