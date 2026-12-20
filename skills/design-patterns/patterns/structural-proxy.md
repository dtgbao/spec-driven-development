---
title: Proxy
category: structural
impact: LOW
popularity: 1
complexity: 2
tags: lazy loading, access control, cache, remote
---

# Proxy

Put a substitute in front of an object to control access to it.

## What problems does it solve?

- A heavy object is necessary only sometimes.
- Each client would duplicate the code for deferred creation or checks.
- You cannot add that code to the class, for example in a closed library.

## When to use it?

| Proxy type | Use |
|---|---|
| Virtual | Create a heavy service only when needed. |
| Protection | Allow only some clients. |
| Remote | Call a service on another server. |
| Logging | Record each request. |
| Caching | Keep results of repeated requests. |
| Smart reference | Release a service that no client uses. |

## How to use it?

1. Declare a service interface. If you cannot, make the proxy a subclass of the service.
2. Make a proxy class that holds a reference to the service.
3. Do the proxy work in each method, then delegate.
4. Usually, let the proxy manage the life cycle of the service.
5. Optionally, add a creation method that returns the proxy or the service.

## Pseudocode

```text
interface VideoService:
    method getVideo(id)

class YouTubeService implements VideoService: ...   // slow

class CachedVideoService implements VideoService:
    private field service: VideoService
    private field cache: map

    method getVideo(id):
        if id not in cache:
            cache[id] = service.getVideo(id)
        return cache[id]
```

## Pros and cons

- Pro: You control the service without the knowledge of clients.
- Pro: You manage the life cycle of the service.
- Pro: The proxy works when the service is not ready.
- Pro: New proxies need no change to the service or clients.
- Con: Many new classes add complexity.
- Con: The response from the service can be slower.

## Relations with other patterns

- [Adapter](structural-adapter.md): Adapter changes the interface. Proxy keeps it.
- [Decorator](structural-decorator.md): Similar structure, different intent. The client composes decorators; a proxy usually manages its service.
- [Facade](structural-facade.md): Both buffer a complex entity. Only a proxy is interchangeable with its service.

## References

- https://refactoring.guru/design-patterns/proxy
- https://refactoring.guru/design-patterns/proxy/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
