---
title: Reading a cloud bill properly
date: 2024-02-15
tags: finops, aws, cost
---

A cloud bill looks like one big number. It's really hundreds of small decisions.

How I read one:

1. **Group by service first.** It shows where the money goes. Usually compute, storage and data transfer.
2. **Then group by tag.** Which project, which environment. Untagged spend is the first thing to fix.
3. **Look at the daily graph, not the monthly total.** A step up on a specific day points straight at the change that caused it.
4. **Check data transfer.** It's the line people forget, and it grows quietly.
5. **Compare commitments to usage.** Savings plans and reserved capacity only save money if you actually use what you committed to.

The goal isn't the smallest bill. It's a bill where every line has a reason.
