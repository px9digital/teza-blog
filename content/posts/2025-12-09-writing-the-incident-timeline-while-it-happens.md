---
title: Writing the incident timeline while it happens
date: 2025-12-09
tags: incidents, operations, runbooks
---

The most useful thing I do during an incident isn't clever. I keep a timeline, in plain text, while it's happening.

## Why bother when you're busy

Because you won't remember. An hour into an outage nobody can say exactly when the alert fired, what was restarted first, or which change made the errors stop. Afterwards everyone has a slightly different story, and the review turns into an argument about the order of events instead of the cause.

A timeline written as you go fixes that. It also helps right now: when someone joins halfway through, you paste it to them instead of explaining it all again.

## What goes in it

One line per event, time first:

```
09:12  Alert: error rate over 5% on the API
09:14  Checked dashboard. Errors started 09:05, only in one region
09:17  Last deploy was 08:58 to that region. Suspect it
09:20  Rolled back to the previous version
09:26  Error rate back under 1%. Watching
09:40  Stable. Incident closed, review tomorrow
```

Keep it to facts and actions. "Suspect it" is fine, because it records what you were thinking and why you acted. Don't stop to make it pretty.

## A few habits that help

- **Use one clock.** Pick UTC or local time and say which. Mixed time zones make a timeline useless.
- **Write the command, not "fixed it".** "Rolled back to v41" can be checked later. "Fixed it" can't.
- **Note what you ruled out.** "DNS fine, checked 09:15" saves the next person ten minutes.
- **One writer.** If several people are working, one person keeps the timeline and everyone tells them what they did.

## After it's over

The timeline becomes the start of the review. The gap between "errors started" and "alert fired" tells you whether your alerting is good enough. The gap between "alert" and "rolled back" tells you whether your rollback is easy enough. Those two numbers usually point to the most useful fix.

It costs a minute or two during the incident. It pays that back every time.
