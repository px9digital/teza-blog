---
title: Terraform apply without the surprise destroy
date: 2026-12-03
moved_from: 2026-12-29
tags: terraform, iac, aws, safety
---

`terraform apply` will do exactly what the plan says. That's the problem. If the plan says "destroy the database" and you skimmed it, Terraform won't ask why.

These are the checks and tricks I'd use to stay out of trouble.

## Learn the four symbols

- `+` creates something new
- `~` changes it in place
- `-` destroys it
- `-/+` destroys it, then makes a new one

The last one catches people. It looks like an update, but anything stored in the old resource is gone. Look for the words **forces replacement** next to a line. That tells you which setting caused it.

The summary at the bottom counts replacements too. "1 to add, 0 to change, 1 to destroy" is often one resource being replaced.

## Apply the plan you read

```bash
terraform plan -out tfplan
terraform show tfplan
terraform apply tfplan
```

If you run a plain `apply`, Terraform makes a fresh plan, and it may not match the one you reviewed. With a saved plan, what you read is what runs. If the state has changed since, Terraform refuses to use it.

## A clean plan is not a promise

This is the one I'd tell everyone. The plan compares your code with what already exists. It doesn't ask AWS whether the new thing can really be created.

Say a server runs in `us-east-1a`, and you change one line:

```hcl
provider "aws" {
  region = "us-east-1"
}

resource "aws_instance" "web" {
  ami               = var.ami_id
  instance_type     = "t3.micro"
  availability_zone = "us-east-2a"   # was us-east-1a
}
```

The zone exists. The problem is that it doesn't match the region in the provider: `us-east-2a` belongs to `us-east-2`, and the provider says `us-east-1`. Terraform doesn't compare the two, so the plan still looks fine: one to destroy, one to add. Then you apply:

1. Terraform destroys the old server. That works.
2. Terraform tries to create the new one. The request goes to `us-east-1`, which has no `us-east-2a`, so AWS answers **invalid availability zone**.

Now you have no server, and Terraform won't bring the old one back.

![By default Terraform destroys the old server, then the new one fails to create, leaving no server. With create_before_destroy the new one fails first, the destroy never runs, and the old server keeps running.](/images/terraform-order.svg)

The same thing can happen with a bucket name someone else owns, a quota you've already used up, or a permission you don't have. None of those show up in the plan.

What helps:

- **Create first, destroy second.** If the create fails, the old one is still running.

```hcl
  lifecycle {
    create_before_destroy = true
  }
```

- **Don't type zone names by hand.** Ask AWS for the ones in your region with the `aws_availability_zones` data source.
- **Try it somewhere that doesn't matter.** A real apply in a test account finds what a plan can't.

Creating first doesn't suit everything. Two resources can't share the same fixed name or IP address, even for a minute. For those, test the change first and have a backup.

## Make deletes impossible to miss

On a long plan, don't trust your eyes. Ask for the deletes only:

```bash
terraform show -json tfplan |
  jq -r '.resource_changes[]
         | select(.change.actions | index("delete"))
         | .address'
```

No output means nothing gets destroyed. In a pipeline, fail the build if this prints anything, and let a person decide.

## Protect what you can't rebuild

```hcl
resource "aws_s3_bucket" "billing" {
  bucket = "example-billing-data"

  lifecycle {
    prevent_destroy = true
  }
}
```

Any plan that would destroy this bucket now stops with an error.

There's a catch: the protection lives inside the block. **Delete the whole block and the protection goes with it.** So also use the cloud's own locks, such as deletion protection on a database and versioning on a bucket.

## Rename without rebuilding

Rename a resource in code and Terraform sees two things: one to destroy, one to create. Tell it they're the same:

```hcl
moved {
  from = aws_iam_role.app
  to   = aws_iam_role.dashboard
}
```

The plan should then say the resource has moved, with nothing destroyed.

## Prefer for_each to count

With `count`, resources are numbered. Remove the first item from a list of five and the other four all shift down by one, so Terraform wants to change or replace them.

With `for_each`, each one has a name. Remove one and only that one goes.

## Stop managing something without deleting it

Sometimes a resource should stay, but leave Terraform's control. Since Terraform 1.7 you can say so in code:

```hcl
removed {
  from = aws_s3_bucket.old_logs

  lifecycle {
    destroy = false
  }
}
```

## If you manage it from code, manage it from code

I run into this one all the time. Someone powers off an instance in the console. I run `terraform plan`, and it says **No changes**.

Terraform isn't broken. My code says the instance should *exist*, and it does. Nothing in the code says it should be *running*, so a stopped server isn't a difference worth fixing.

So say it:

```hcl
resource "aws_ec2_instance_state" "web" {
  instance_id = aws_instance.web.id
  state       = "running"
}
```

Now if someone stops the instance, the plan shows `stopped` changing to `running`, and an apply starts it again.

The lesson is bigger than one server: **Terraform only corrects what you've written down.** If a setting matters, put it in the code. If it isn't there, nobody is watching it.

And once it's in code, change it in code. A quick fix in the console gets undone by the next apply, usually by someone who has no idea why it was there.

One exception: if something stops the server on purpose, such as a night-time schedule to save money, don't also pin it to `running`. The two will keep undoing each other.

## Check which account you're in

The right plan in the wrong account is still a disaster. Let the provider refuse:

```hcl
provider "aws" {
  region              = "ap-southeast-2"
  allowed_account_ids = ["111122223333"]
}
```

## My list before I type yes

1. Am I in the right account and the right folder?
2. Does the summary say **0 to destroy**, or can I name each one and say why?
3. Is everything that holds data free of `-/+`?
4. Is there a backup, and have I ever restored one?
5. If the create fails after the destroy, what am I left with?
6. Can I explain every line to someone else?

If I don't like one of the answers, I don't apply. The plan will still be there after a coffee.

For the rest of my Terraform habits, see [what state is and why you lock it](/index.php/2025/04/03/terraform-state-what-it-is-and-why-you-lock-it/).
