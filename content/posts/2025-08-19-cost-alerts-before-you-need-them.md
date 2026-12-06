---
title: Cost alerts before you need them
date: 2025-08-19
tags: finops, cloud, cost
---

The worst time to think about cloud cost is after the bill arrives.

Every account I create now gets three things on day one:

- **A budget with alerts** at 50%, 80% and 100%. Cheap, and it means a surprise shows up in my inbox, not on my card.
- **Tags on everything:** project, environment, who manages it. Without tags, a cost report is just a big number.
- **A spend-anomaly alert.** Budgets catch slow creep; anomaly alerts catch the sudden jump, like something stuck in a loop or a leaked key being abused.

The other lesson: look for things that run when nobody is watching. A service quietly restarting all day, a test environment left on over a long weekend, logs you never read but pay to store. Most waste isn't one big mistake, it's small things nobody turned off.
