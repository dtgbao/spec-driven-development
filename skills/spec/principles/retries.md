# Retries

A client, a queue or a job can send the same write two times. Two equal requests must have the effect of one.

## Rules

- **Three outcomes**: a call to another system succeeds, fails or stays unknown. A timeout does not tell you if the effect occurred.
- **Key from the intent**: the key is the same for each retry of one intent, and different for two intents. Use an ID that exists before the first try, such as the order ID. A time or a new random value in each try is not a key.
- **Claim in one operation**: a unique constraint or a conditional write selects the winner. A read and then a write is a race.
- **Record first**: save the intent before the outside call. After a crash, the record shows what is not complete.
- **Same key, different data**: refuse it with an error. Do not return the first result.
- **Second request during the first**: refuse it, wait with a limit, or return "pending". Do not let it continue.
- **Keep the key long enough**: longer than the longest retry path, also the replay of a failed queue.
- **Natural repeat safety is better**: "set the status to paid" needs no key. "Add 10" needs one.

## Proof

- Send the same request two times. The effect occurs one time.
- Send two equal requests at the same time to the real store. A fake in memory does not show the race.

## Gaps

The request often does not answer these questions. The answer is a decision, not a default.

- What does the user see after a second submit?
- Who completes or cancels a write with an unknown outcome?
