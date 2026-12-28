---
title: Reading a CloudFormation change set before you run it
date: 2026-03-12
moved_from: 2026-12-29
tags: aws, cloudformation, iac
---

CloudFormation was my first real infrastructure as code. The templates took a while to learn. The habit that mattered more was reading the change set.

## Preview first, always

A change set is CloudFormation telling you what it's about to do. Creating one changes nothing.

```bash
aws cloudformation deploy \
  --stack-name my-stack \
  --template-file template.yaml \
  --no-execute-changeset
```

Then read it, and only run it if every line makes sense.

## The word to look for

Each change has an action and, for updates, a `Replacement` value:

- **Add:** something new. Usually safe.
- **Modify, Replacement: False:** changed in place.
- **Modify, Replacement: True:** the old one is deleted and a new one is made. On a bucket, a table or a role that others use, stop here.
- **Remove:** exactly what it says.

Small edits can cause a replacement. Renaming a resource is the classic one, because for many resources the name can't be changed in place.

## Protect the things you can't rebuild

- **`DeletionPolicy: Retain`** on data. If the stack goes, the bucket or table stays.
- **`UpdateReplacePolicy: Retain`** as well. The first one doesn't cover replacements.
- **Termination protection** on stacks that matter.
- **A stack policy** that denies replacing or deleting the data resources.

## Let stacks tell others what they made

Put names and ARNs in `Outputs`. Anything that needs the table name should read it from the stack, not rebuild it from a naming rule. Naming rules change, and then two things quietly disagree.

## When it fails

CloudFormation rolls back, which is good, but the last error on the screen is often not the real one. Scroll to the *first* failure in the events. Everything after it is usually just the clean-up.

I use Terraform for most new work now, and I read its plans the same way. The tool is different, but the question is the same: what will this delete?
