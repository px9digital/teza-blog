---
title: Looking back: from a notepad file to Terragrunt
date: 2026-12-29
tags: aws, terraform, terragrunt, career, automation
---

Nobody starts with everything in code. Here's my path so far: how I went from clicking through the AWS console to rolling out changes across many accounts from code.

I'm writing this at the end of 2026, looking back over a bit more than five years.

## Stage 1: the console and a notepad

I started by setting up AWS accounts by hand. The settings lived in a notepad file, and I worked down the list one screen at a time.

It works for one account. It also teaches you what every option does, which I still use. But a notepad can't tell you which step you skipped.

## Stage 2: scripts in CloudShell

The next step was small: the same clicks, written as commands and run in CloudShell. No server, no setup, and the login is already there.

Scripts are faster and they're consistent. What they don't know is what already exists. Run one twice and it either fails or makes a second copy, unless you write the checks yourself. That's where my habit of [making scripts safe to run twice](/index.php/2025/06/02/scripts-that-are-safe-to-run-twice/) comes from.

## Stage 3: CloudFormation

With CloudFormation I stopped describing the steps and started describing the result. AWS works out what to create, change or remove, and a change set shows it to me first.

This is also when infrastructure became something I could review, instead of something I remembered.

## Stage 4: Terraform

Then there was a second cloud to look after, and CloudFormation only speaks AWS. I didn't want two tools and two sets of habits, so I moved new work to Terraform.

I didn't rewrite what already worked. Some of my stacks are still CloudFormation today, and that's fine. A tool change isn't a reason to touch something that's running well.

## Stage 5: Terragrunt

Terraform is great for one environment. When the same policy has to go to a long list of accounts, you end up copying the same few files into a folder for each one.

Terragrunt removes the copying. The code lives in one place, and each account's folder holds only what's different about it. A script generates the folders, and runs go out in parallel batches.

## Stage 6: no machine to look after

For a while those rollouts ran from one EC2 server. It did the job, but it was one more thing to patch, secure and pay for between runs.

Now the same tools live in a container that starts when I need it and stops when it's finished. The rollout is the same. There's just nothing left running afterwards.

## What stayed the same

The tools changed five times. These didn't:

- **Look before you change.** A dry run, a change set or a plan. The name changes, the habit doesn't.
- **One account first, then the rest.**
- **Write down why.** Code shows what you did. It rarely shows the reason.
- **Move on when the old way hurts,** not when something new appears.

If you're at the notepad stage, you're not behind. Pick the job you do most often and write it as a script this week. That's how all of this started.
