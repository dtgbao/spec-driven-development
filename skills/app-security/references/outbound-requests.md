# Outbound requests

The app requests an address that a person gives. The app is inside the network, so the person reaches systems that they cannot reach alone. The name of this weakness is server-side request forgery (SSRF).

## Select the host from a list

Most features need only a few hosts. Then the person selects a name, and the app builds the address.

**Incorrect (the check reads the start of the text):**

```python
def report_url(source: str) -> str:
    if not source.startswith("https://api.example.com"):
        raise ValueError("unknown source")
    return source
```

**Correct (the app builds the address):**

```python
SOURCES = {"sales": "https://api.example.com/v1/sales", "stock": "https://stock.example.com/v2/items"}


def report_url(source: str) -> str:
    return SOURCES[source]
```

```typescript
const SOURCES = new Map([
  ["sales", "https://api.example.com/v1/sales"],
  ["stock", "https://stock.example.com/v2/items"],
]);

function reportUrl(source: string): string {
  const url = SOURCES.get(source);
  if (!url) throw new Error("unknown source");
  return url;
}
```

**Prove it:** send `https://api.example.com@127.0.0.1/` and `https://api.example.com.evil.example/`. The answer is 422, and the app makes no request.

Reference: [OWASP: Server-Side Request Forgery Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)

## For any host, connect to the address that you checked

A webhook or a link preview needs any public host. A name can point to an inside address, or change between the check and the request.

**Incorrect (checks the name, then the client looks it up again):**

```python
import socket
import urllib.parse


def connect(url: str) -> socket.socket:
    host = urllib.parse.urlsplit(url).hostname or ""
    if socket.getaddrinfo(host, 443)[0][4][0].startswith(("127.", "10.", "192.168.")):
        raise ValueError("inside address")
    return socket.create_connection((host, 443), timeout=5)
```

**Correct (one lookup, and only public addresses):**

```python
import ipaddress
import socket
import urllib.parse


def connect(url: str) -> socket.socket:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        raise ValueError("only https")
    found = {item[4][0] for item in socket.getaddrinfo(parts.hostname, 443, type=socket.SOCK_STREAM)}
    for text in found:
        address = ipaddress.ip_address(text)
        address = getattr(address, "ipv4_mapped", None) or address
        if not address.is_global or address.is_multicast:
            raise ValueError("inside address")
    return socket.create_connection((found.pop(), 443), timeout=5)
```

```typescript
import { lookup } from "node:dns/promises";
import { connect as open, type Socket } from "node:net";
import ipaddr from "ipaddr.js";

async function connect(url: string): Promise<Socket> {
  const { protocol, hostname } = new URL(url);
  if (protocol !== "https:") throw new Error("only https");
  const found = await lookup(hostname.replace(/^\[|\]$/g, ""), { all: true });
  for (const { address } of found) {
    if (ipaddr.process(address).range() !== "unicast") throw new Error("inside address");
  }
  return open({ host: found[0].address, port: 443 });
}
```

Then start TLS on this connection with the host name of the URL, so that the certificate check still works. Follow no redirect, or do the full check for each one. Set a limit for the time and for the size of the answer.

**Prove it:** register the webhooks `https://127.0.0.1/`, `https://[::1]/`, `https://169.254.169.254/` and `https://localhost/`. Each one gives 422. A test server that answers with a redirect to `http://127.0.0.1/` gets no second request.

Reference: [OWASP: Server-Side Request Forgery Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)

## Also

- The network is the second layer: the worker that calls user addresses cannot reach inside systems or the metadata address of the cloud.
- Do not show the answer or the error of the other server to the user. Show only "not reachable".
- A PDF maker, an image converter and a headless browser also load addresses from their input.
- Send no key and no cookie of the app to a host that a user gives.
