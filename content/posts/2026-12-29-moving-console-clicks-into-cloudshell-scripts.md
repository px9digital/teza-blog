---
title: Moving console clicks into CloudShell scripts
date: 2026-01-22
moved_from: 2026-12-29
tags: aws, bash, automation
---

Before I had any infrastructure as code, I had CloudShell. It was the cheapest upgrade I ever made to how I work: a terminal in the browser, already logged in, with nothing to install.

## Start with the job you repeat

Don't try to script everything. Pick the task you did more than twice this month, and write down the clicks as commands. The first version can be five lines.

## One login, many accounts

Most of my work is across a group of AWS accounts. The pattern is always the same: sign in to one central account, take a short-lived role in each target, do the work, move on.

```bash
set -euo pipefail

while read -r acct; do
  creds=$(aws sts assume-role \
    --role-arn "arn:aws:iam::${acct}:role/${ROLE_NAME}" \
    --role-session-name rollout \
    --query 'Credentials.[AccessKeyId,SecretAccessKey,SessionToken]' \
    --output text)
  read -r id secret token <<< "$creds"

  AWS_ACCESS_KEY_ID="$id" AWS_SECRET_ACCESS_KEY="$secret" \
  AWS_SESSION_TOKEN="$token" ./do_one_account.sh "$acct"
done < accounts.txt
```

Nothing long-lived is stored, and each account's credentials are only used for that account's step.

## Check before you create

A script has no memory. So ask AWS first:

```bash
if aws iam get-role --role-name "$NAME" >/dev/null 2>&1; then
  echo "$acct: already there, skipping"
else
  aws iam create-role --role-name "$NAME" \
    --assume-role-policy-document file://trust.json
fi
```

That one check is what lets you run it again after a failure without thinking.

## Where it stops working

- **It can't show you a preview.** You find out what a script does by running it, unless you build a dry run yourself.
- **It doesn't notice drift.** If someone changes a setting later, the script won't know.
- **CloudShell sessions time out.** Long runs need to be able to pick up where they stopped.

Those three limits are the reason I moved on to CloudFormation. But I still reach for a script when I need an answer rather than a resource: which accounts have this role, and which ones don't?
