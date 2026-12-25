# Retries and queues

A client, a queue or a job can send the same write two times. Two equal requests must have the effect of one.

## Rules

- **Three outcomes**: a call to another system succeeds, fails or stays unknown. A timeout does not tell you if the effect occurred.
- **Key from the intent**: the key is the same for each retry of one intent, and different for two intents. Use an ID that exists before the first try, such as the order ID. A time or a new random value in each try is not a key.
- **Claim in one operation**: a unique constraint or a conditional write selects the winner. A read and then a write is a race.
- **Record first**: save the intent before the outside call. After a crash, the record shows what is not complete.
- **Outbox**: a save and a message to a broker are two systems, so a stop between them loses one. If both must occur, save the message in the same transaction. A relay sends it later, maybe two times. A job table in the same database needs no relay. If a lost message is acceptable, send it after the commit.
- **Same key, different data**: refuse it with an error. Do not return the first result.
- **Second request during the first**: refuse it, wait with a limit, or return "pending". Do not let it continue.
- **Keep the key long enough**: longer than the longest retry path, also the replay of a failed queue.
- **Natural repeat safety is better**: "set the status to paid" needs no key. "Add 10" needs one.
- **Retry only what can heal**: a timeout, a lost connection, a 429 or a 5xx. A refused input fails immediately.
- **Backoff with jitter**: wait a random time from 0 to `min(limit, base * 2^attempt)`. A fixed delay sends all clients back at the same moment. Obey a `Retry-After` answer.
- **One layer retries**: three layers with three attempts each make 27 calls.
- **Each job has an end**: a time limit, a number of attempts, and a failed state or a dead letter queue. A person can see it and start the job again.
- **Acknowledge after the save**: a job that is confirmed first is lost when the worker stops. The queue waits longer than the longest job before it gives the job again.

## Proof

- Send the same request two times. The effect occurs one time.
- Stop the process between the save and the message. The message still goes out.
- Send two equal requests at the same time to the real store. A fake in memory does not show the race.
- Stop the worker between two steps. The next run completes the work.

## Gaps

The request often does not answer these questions. The answer is a decision, not a default.

- What does the user see after a second submit?
- Who completes or cancels a write with an unknown outcome?
