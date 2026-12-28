---
title: Choosing Terraform when a second cloud arrives
date: 2026-05-14
moved_from: 2026-12-29
tags: terraform, iac, cloudformation
---

I didn't move to Terraform because CloudFormation was bad. I moved because there was a second cloud to manage, and CloudFormation only does AWS.

Two clouds could have meant two tools, two sets of reviews and two ways to make the same mistake. One tool for both was the simpler answer.

## What got better

- **One way of working.** Write, plan, review, apply. It's the same steps whichever cloud is underneath.
- **Plans are easy to read.** They're plain text, so they can go in a ticket or a pull request.
- **Modules.** The parts I kept rebuilding became something I could reuse.

## What got harder

- **State is my job now.** CloudFormation keeps track of its resources for you. Terraform hands you a state file, and you have to store it, lock it and protect it. [Here's how I treat it](/index.php/2025/04/03/terraform-state-what-it-is-and-why-you-lock-it/).
- **No automatic rollback.** If an apply fails halfway, it stays halfway. You fix the cause and apply again.
- **One tool isn't one skill.** Terraform doesn't make the clouds the same. A network or a role still works differently on each, and you still need to know how.

## Don't migrate for the sake of it

The stacks that already worked in CloudFormation stayed there. Moving a running resource between tools is risky, and the person using it sees no benefit.

My rule is simple: **each resource belongs to one tool.** New things go in Terraform. Old things stay put until there's a real reason to touch them. What you must avoid is both tools managing the same resource, because each one will keep undoing the other.

## Would I choose it again?

For more than one cloud, yes. For AWS only, with a small team that already knows CloudFormation, I'd think twice. The best tool is often the one people around you can fix when you're away.
