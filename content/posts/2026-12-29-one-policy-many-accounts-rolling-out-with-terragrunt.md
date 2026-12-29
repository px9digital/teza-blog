---
title: One policy, many accounts: rolling out with Terragrunt
date: 2026-09-24
moved_from: 2026-12-29
tags: terraform, terragrunt, aws, automation
---

Terraform is comfortable with one environment. The trouble starts when the same policy has to go to a long list of accounts. You copy a folder, change two values, and repeat until you've made a mistake somewhere in the middle.

Terragrunt is a thin layer on top of Terraform that removes the copying.

## The layout

```
modules/
  account-policy/        the real Terraform, written once
live/
  root.hcl               state and provider settings, shared
  account-a/terragrunt.hcl
  account-b/terragrunt.hcl
```

Each account's file is tiny:

```
include "root" {
  path = find_in_parent_folders("root.hcl")
}

terraform {
  source = "../../modules/account-policy"
}

inputs = {
  account_name = "account-a"
}
```

The shared file works out the state path from the folder name, so every account gets its own state. A mistake in one can't damage the others.

## Generate the folders

If the files only differ by a few values, don't write them by hand. Keep one list of accounts and let a small script create the folders. Adding an account becomes one new line in a list.

## Roll out in batches

![One list of accounts and one shared module feed a script that makes the folders. Then plan every account, apply to one and check, apply the rest in batches, and plan again to see No changes.](/images/terragrunt-rollout.svg)

1. **Plan everything.** Nothing changes yet. Look for the account whose plan is different from the rest, because that one is telling you something.
2. **Apply to one account** and check the result in the console.
3. **Run the rest in parallel**, with a limit on how many go at once. Too many and you hit API rate limits.
4. **Plan again at the end.** Every account should say "No changes".

If a run stops halfway, start it again. Accounts that are already done have nothing to change, so they pass straight through.

## What to be careful with

- **A shared module is shared risk.** One bad edit reaches every account. That's why step 2 exists.
- **Access policies can lock you out.** Test on an account you can get into another way.
- **Keep the exceptions visible.** If one account needs to be different, put it in that account's file with a comment. Don't hide it in the module.

The goal is boring: the same change, everywhere, with proof at the end that it landed.
