# Monitoring

After a release, the team must see a fault or misuse before a customer tells them.

## Write an alert that says what to do

An alert for each error is noise, and people stop to read it. An alert for misuse needs a limit, an owner and a first step.

**Incorrect (each failure, and no next step):**

```yaml
groups:
  - name: security
    rules:
      - alert: LoginFailed
        expr: login_failed_total > 0
```

**Correct (an unusual number, for some minutes, with a first step):**

```yaml
groups:
  - name: security
    rules:
      - alert: ManyFailedLogins
        expr: sum(rate(login_failed_total[5m])) > 5 * sum(rate(login_failed_total[1d] offset 1d)) + 1
        for: 5m
        labels:
          severity: page
          owner: accounts-team
        annotations:
          summary: Failed logins are 5 times higher than yesterday
          runbook: docs/runbooks/failed-logins.md
```

**Prove it:** make failed logins in the test environment. The owner gets one message, and the page of the first step exists.

Reference: [Prometheus: Alerting](https://prometheus.io/docs/practices/alerting/)

## Also

- Send an alert for what users feel: requests that fail, slow answers, a queue that does not move. A high CPU or one restart goes only on a dashboard.
- Use two severities: `page` for "act now", and `ticket` for "act this week". People ignore a third one.
- Take the limit and its time from the goal of the service or from old data, not from a guess.
- Good first alerts for misuse: many refused requests of one account, a new admin, a changed right, a secret that somebody reads from a new place, a log that stops.
- Good first alerts for a fault: the part of the requests that fail, the time of a slow request, the age of the oldest job that waits.
- Write the version of the release into each log line, and mark each release in the graphs. Then the team sees which release brought a fault.
- The logs of all parts go to one place, with one ID for each request. Set how long they stay. Only the people who need them can read them.
- After an incident, write the cause and one new test or alert. Do not write the name of a person.
