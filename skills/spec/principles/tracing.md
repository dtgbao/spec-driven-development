# Tracing

A trace shows one request on its way through all processes. It tells where the time goes. One span is one part of that way.

## Rules

- **The library of the app wins**: if it has none, the user selects one. OpenTelemetry is the standard, and most systems read it.
- **Automatic spans first**: the library makes them for HTTP, gRPC and the usual database clients. Start it before all other code.
- **Few spans of your own**: add one only for a real unit of work, such as "send the mail". A function is not one.
- **The context crosses each border**: put it into each header and each queue message, and read it on the other side. Else the trace ends there.
- **Connect it with the logs**: each span has the correlation ID, or each log has the ID of the trace.
- **Fields to search for**: give a span the ID of the item and the type of the error. A span has no secret and no personal data.
- **An error is a status and a log**: set the status of the span to an error, and write the log. OpenTelemetry deprecates `recordException`.
- **Keep a sample**: a trace for each request is expensive. Start with a small part. Keep each trace with an error, if the system can select after the request.
- **Check the output**: follow one request through all processes. No span is alone.

## Example

```typescript
import { context, propagation, SpanStatusCode, trace } from '@opentelemetry/api';

type Message = { loanId: number; correlationId: string; headers: Record<string, string> };
const tracer = trace.getTracer('loans');

/** The request puts its context into the message. */
export function message(loanId: number, correlationId: string): Message {
  const headers: Record<string, string> = {};
  propagation.inject(context.active(), headers);
  return { loanId, correlationId, headers };
}

/** The worker continues the same trace. */
export function work<T>(msg: Message, run: () => Promise<T>): Promise<T> {
  const parent = propagation.extract(context.active(), msg.headers);
  const attributes = { 'loan.id': msg.loanId, 'app.correlation_id': msg.correlationId };
  return tracer.startActiveSpan('mail.send', { attributes }, parent, async (span) => {
    try {
      return await run();
    } catch (err) {
      span.setAttribute('error.type', (err as NodeJS.ErrnoException).code ?? 'unknown');
      span.setStatus({ code: SpanStatusCode.ERROR });
      throw err;
    } finally {
      span.end();
    }
  });
}
```

The span of the worker has the trace ID of the request, and the span of the request as its parent.

## Gaps

- Which path crosses two or more processes? With one process, the logs are usually sufficient.
- Who pays for the storage, and how long do the traces stay?
