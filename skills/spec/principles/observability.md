# Observability

Code that nobody can observe is code that nobody can operate. A person or an agent must learn from the logs what occurred, with no debugger and no guess.

## Signals

| Signal | Answers | Cost | Use it |
|---|---|---|---|
| Log | Why did this one case fail? `mail_failed` with its error code | Grows with the traffic | Always |
| Metric | How often, and how fast? The p99 of the calls to the mail server | Fixed for each series | The app has metrics, or the user asks |
| Trace | Where did the time go between the services? One slow checkout | Grows with the requests, so most apps keep a sample | The app has traces, or the user asks |

## Events that need a log

| Event | Level |
|---|---|
| A run ends: a request, a job or a command, with its result and its duration | `info` |
| An outside call ends: the system, the status, the duration and the attempts | `info`, or `warn` after a retry or a fallback |
| A failure that somebody must examine | `error` |
| A change that the business counts, such as "loan renewed" | `info` |

## Rules

- **Questions first**: before the code, write 2 to 4 questions of the person who operates the flow, such as "why did a member get no mail?". Each question has a log, and each log answers one.
- **A correlation ID is mandatory**: make it where the run starts, and put it on each line. The logger of the run adds it, so that no line can miss it. An ID from outside is input: accept it only in a fixed form.
- **The ID goes with the work**: each job and each call to your own services gets the ID and the trigger. Another company gets the ID only if its API has a field for it. Log the request ID that it returns.
- **The life of an ID**: a request, its job and all attempts share one ID, and the field `attempt` counts. A new start by a person is a new run with a new ID. Its first line also has the old one.
- **Name the trigger**: if a schedule, a route and a person can start the same job, each line says which one did.
- **A name and fields**: the field `event` has a fixed name, such as `mail_failed`. Each value has its own field. The message is a fixed text with no value in it.
- **One object for each line**: the output is JSON. The system log of a device can have no fields: there, write `mail_failed correlation_id=7f3a loan_id=17 attempt=5` as the text. Check the real output, because some loggers drop the fields by default.
- **Enough to act**: a failure has the ID of the item, the cause, the attempt and what occurs next.
- **One failure, one log**: the code that handles the failure writes it. The code between only passes the error on. An empty `catch` hides the failure.
- **No noise**: write no line for a start, a function or a step. If one line answers for two events, write one. `debug` has details, and it is off in the production.
- **No private data**: never a secret, a full body or personal data. Select the fields by name, and write an ID. The only exception is a failed login with no ID.
- **The logger of the app wins**: if it has none, use the one of the language or the framework. Do not write your own. If the present one writes only text, new lines use the logger with fields of the same language. Change an old line only where you edit its code.
- **The right place**: a server and a command write to the place that the app uses. A command never writes a log to `stdout`, because that is its result. An app on a device writes to the log of the system.
- **A log does not stop the work**: a logger that fails does not fail the request.

## Example

```typescript
import { randomUUID } from 'node:crypto';
import pino, { type Logger } from 'pino';

type Trigger = 'route' | 'schedule' | 'person';
type Loan = { id: number; email: string };
type Mailer = { send(to: string): Promise<void> };
const logger = pino({ messageKey: 'message', formatters: { level: (label) => ({ level: label }) } });

// each run starts here. A job passes the ID and the trigger of its request
export const runLog = (trigger: Trigger, correlationId: string = randomUUID()): Logger =>
  logger.child({ correlationId, trigger });

export async function sendLast(loan: Loan, mailer: Mailer, attempt: number, log: Logger): Promise<boolean> {
  const start = performance.now();
  const call = () => ({ loanId: loan.id, provider: 'smtp', attempt, durationMs: Math.round(performance.now() - start) });
  try {
    await mailer.send(loan.email);
  } catch (err) {
    const errorCode = (err as NodeJS.ErrnoException).code ?? 'unknown';
    // why did a member get no mail?
    log.error({ event: 'mail_failed', ...call(), errorCode }, 'mail failed');
    return false;
  }
  // is the mail server slow?
  log.info({ event: 'mail_sent', ...call() }, 'mail sent');
  return true;
}
```

The first line that comes out, without its time, process and host:

```json
{"level":"error","correlationId":"7f3a","trigger":"route","event":"mail_failed","loanId":17,"provider":"smtp","attempt":5,"durationMs":2,"errorCode":"ECONNREFUSED","message":"mail failed"}
```

## Gaps

- Which failure does nobody see today? Who must learn of it?
- Do logs leave the device of the user? This touches privacy, so it is never a default.
