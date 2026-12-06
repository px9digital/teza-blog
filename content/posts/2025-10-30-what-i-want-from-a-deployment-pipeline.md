---
title: What I want from a deployment pipeline
date: 2025-10-30
tags: cicd, devops
---

A pipeline isn't there to make deploys fast. It's there to make them boring.

The checks I want before anything reaches production:

- **Protected main branch.** Changes go through a pull request, never straight in.
- **Tests and policy checks on every PR.** Unit tests, plus rules that catch risky infrastructure (open access, missing encryption) before a human even looks.
- **A preview of the change.** Seeing exactly what will be created, changed or deleted is worth more than any number of green ticks.
- **Approval before release.** Someone other than the author says yes.
- **Small blast radius first.** One environment or region, check it, then the rest.
- **Freeze windows.** Some days are too important to change anything.
- **Least-privilege pipeline roles.** The pipeline can deploy what it needs to and nothing else.

None of this is exciting. That's the point.
