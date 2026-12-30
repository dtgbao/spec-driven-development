# Metrics

A metric is a number over time. It tells that something is wrong, and a log tells why.

## Rules

- **The library of the app wins**: if it has none, the user selects one. The options below are the usual ones, and the library of a vendor that the user has is one too.
- **Rate, errors and duration**: measure these three for each route, each job and each outside call. One histogram with the label `outcome` gives all three.
- **Use, waiting work and errors**: measure these three for each queue, pool and worker. Examples are the busy connections and the age of the oldest job.
- **Percentiles, never an average**: an average hides the one user of 100 who waits for a long time. Use a histogram, and read the p50, the p95 and the p99.
- **Limits that fit**: select the limits of the histogram around the time that the user accepts.
- **Labels from a small, fixed set**: each combination of labels is a new series that costs memory. Use the pattern of the route, the class of the status such as `5xx`, or the name of the provider.
- **Never an ID as a label**: also no email, full address or text of an error. They go into a log.
- **A unit in each metric**: use seconds and bytes.
- **Check the output**: send test traffic, and look at the series, the labels and the values.

## Options

| Library | Select it if | Limit |
|---|---|---|
| OpenTelemetry | The app also needs traces, or the system that stores the metrics can change | More setup |
| Prometheus client of the language | A Prometheus server reads the metrics, and the app needs no traces | The server reads a route of the app, so a short command or a device needs another way |

## Example

With OpenTelemetry:

```typescript
import { metrics } from '@opentelemetry/api';

const duration = metrics.getMeter('loans').createHistogram('mail.send.duration', {
  description: 'Time of a call to the mail server',
  unit: 's',
  advice: { explicitBucketBoundaries: [0.05, 0.1, 0.25, 0.5, 1, 2.5, 5] },
});

/** One histogram gives the rate, the errors and the duration. */
export async function measured<T>(provider: 'smtp', call: () => Promise<T>): Promise<T> {
  const start = performance.now();
  let outcome = 'error';
  try {
    const result = await call();
    outcome = 'ok';
    return result;
  } finally {
    duration.record((performance.now() - start) / 1000, { provider, outcome });
  }
}
```

With the Prometheus client, only the histogram and its call change. The route `/metrics` returns `await register.metrics()`, and only the Prometheus server can reach it:

```typescript
import { Histogram } from '@prometheus-io/client';

const duration = new Histogram({
  name: 'mail_send_duration_seconds',
  help: 'Time of a call to the mail server',
  labelNames: ['provider', 'outcome'],
  buckets: [0.05, 0.1, 0.25, 0.5, 1, 2.5, 5],
});

duration.observe({ provider, outcome }, (performance.now() - start) / 1000);
```

With each library, two good calls and one refused call give two series: `ok` with the count 2, and `error` with the count 1.

## Gaps

- Which number tells the user that the feature is broken?
- Who looks at the metric, and where?
