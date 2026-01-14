# Manage Certificates

This guide covers TLS certificate management for both servers and clients.

## Server Certificates

### Auto-Generated Certificates

The simplest option is to let Amatl generate certificates automatically:

```bash
amatl serve ./public
```

This creates:

- `~/.amatl/certs/<hostname>.crt` - Certificate
- `~/.amatl/certs/<hostname>.key` - Private key

The certificate is:

- Self-signed
- Valid for 365 days
- Automatically regenerated if missing

### Using Your Own Certificates

For production, use proper certificates:

```bash
amatl serve ./public --cert /path/to/cert.pem --key /path/to/key.pem
```

Or in `server.toml`:

```toml
[server]
cert_path = "/etc/ssl/scroll/cert.pem"
key_path = "/etc/ssl/scroll/key.pem"
```

### Getting Certificates

Options for obtaining TLS certificates:

1. **Let's Encrypt** - Free, automated certificates (requires domain validation)
2. **Self-signed** - For development/testing
3. **Commercial CA** - For production without Let's Encrypt

For self-signed certificates, Amatl's auto-generation is sufficient.

## Client Certificate Trust (TOFU)

Amatl uses Trust-On-First-Use (TOFU) for client-side certificate verification.

### How TOFU Works

1. **First connection**: Certificate is automatically trusted and stored
2. **Subsequent connections**: Certificate is verified against stored fingerprint
3. **Certificate change**: Connection is rejected with a warning

### Trusting Certificates

Trust a server's certificate manually:

```bash
amatl tofu trust example.net
amatl tofu trust example.net --port 5700
```

This connects to the server and stores its certificate fingerprint.

### Listing Trusted Hosts

```bash
amatl tofu list
```

Output:

```
┌─────────────────────────────────────────────────────────────────┐
│                      Known Hosts (TOFU)                         │
├──────────────┬──────┬──────────────────┬────────────┬──────────┤
│ Hostname     │ Port │ Fingerprint      │ First Seen │ Last Seen│
├──────────────┼──────┼──────────────────┼────────────┼──────────┤
│ example.net  │ 5699 │ a1b2c3d4e5f6...  │ 2024-01-15 │ 2024-01-20│
│ localhost    │ 5699 │ f6e5d4c3b2a1...  │ 2024-01-10 │ 2024-01-20│
└──────────────┴──────┴──────────────────┴────────────┴──────────┘
```

### Revoking Trust

Remove a host from the trust database:

```bash
# Revoke specific port
amatl tofu revoke example.net --port 5699

# Revoke all entries for a host
amatl tofu revoke example.net --force
```

### Export and Import

Back up or transfer your trust database:

```bash
# Export to TOML
amatl tofu export trusted.toml

# Import from TOML
amatl tofu import trusted.toml

# Import and replace all existing entries
amatl tofu import trusted.toml --replace
```

The export format is human-readable TOML:

```toml
[[hosts]]
hostname = "example.net"
port = 5699
fingerprint = "sha256:a1b2c3d4..."
first_seen = "2024-01-15T10:30:00Z"
last_seen = "2024-01-20T15:45:00Z"
```

## Handling Certificate Changes

When a server's certificate changes, you'll see an error:

```
Certificate Changed!
Host: example.net:5699
Expected fingerprint: a1b2c3d4...
Received fingerprint: x9y8z7w6...

This could indicate:
  1. A man-in-the-middle attack
  2. Legitimate certificate renewal

To trust the new certificate, run:
  amatl tofu trust example.net --port 5699
```

Before trusting the new certificate:

1. **Verify legitimately** - Contact the server operator if possible
2. **Check timing** - Did the certificate just expire?
3. **Be cautious** - If unsure, don't trust automatically

## Programmatic Certificate Management

### Client with Custom TOFU Database

```python
from pathlib import Path
from tlacacoca import TOFUDatabase
from amatl import ScrollClient

# Use a custom database location
db = TOFUDatabase(Path("./my-tofu.db"))

async with ScrollClient(tofu_db=db) as client:
    response = await client.get("scroll://example.net/")
```

### Disable Auto-Trust

```python
# Don't automatically trust new certificates
async with ScrollClient(auto_trust=False) as client:
    # Will raise error on first connection to unknown host
    response = await client.get("scroll://example.net/")
```

### Handle Certificate Mismatch

```python
from amatl import ScrollClient
from amatl.client import CertificateMismatchError

try:
    async with ScrollClient() as client:
        response = await client.get("scroll://example.net/")
except CertificateMismatchError as e:
    print(f"Certificate changed for {e.hostname}:{e.port}")
    print(f"Old: {e.expected_fingerprint}")
    print(f"New: {e.received_fingerprint}")

    # Decide whether to trust the new certificate
    if user_confirms_trust():
        # Re-trust manually via CLI or database API
        pass
```

## TOFU Database Location

The default TOFU database is stored at:

```
~/.amatl/tofu.db
```

This is an SQLite database managed by the `tlacacoca` library.

## Security Considerations

1. **Protect the TOFU database** - It contains your trust decisions
2. **Verify certificate changes** - Don't blindly trust new certificates
3. **Use proper certificates in production** - Self-signed is fine for development
4. **Export backups** - Keep a copy of your trust database

## See Also

- [Security Model](../explanation/security-model.md) - How TOFU works
- [Client API](../reference/api/client.md) - Client configuration options
