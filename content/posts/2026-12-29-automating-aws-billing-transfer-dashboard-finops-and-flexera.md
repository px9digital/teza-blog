---
title: Automating AWS Billing Transfer: exports, a dashboard and Flexera
date: 2026-08-20
moved_from: 2026-12-29
tags: aws, finops, billing, automation, flexera
---

AWS Billing Transfer lets one organisation take over the bill for another without owning its accounts. It's useful when a business handles billing for many resellers and their customers. It also creates a lot of small, repeated jobs, and doing them by hand is how mistakes get into invoices.

I built the automation for that, across five AWS payer accounts. Everything runs inside AWS. Here's how the parts fit together, and what went wrong.

## The job

Every time a billing transfer starts, someone has to:

- notice it, and tell the team that raises the orders
- create a cost export for that relationship, with the right name, in the right bucket
- make sure the cost tool can read it
- keep checking that the data is still arriving

One relationship is ten minutes of clicking. A long list of them, every month, needs a system.

## Why it lives in the payer accounts

There are three levels: a customer, the reseller who looks after them, and the payer account at the top that receives the bill. We had one of those payer accounts for each country.

I put everything at that top level. The payer account can already see every relationship under it, so the exports are created there and written to S3 there. The resellers and customers don't have to install or maintain anything, and a new relationship is picked up without anyone setting it up.

![The billing automation. A new billing transfer is picked up by Lambda, which records it in DynamoDB, creates missing cost exports in S3 and emails the team through SNS. The dashboard shows the status. Separately, scripts create older-format reports in S3 that Flexera reads.](/images/billing-automation.svg)

## Part 1: exports that create themselves

A CloudFormation stack in each payer account does the routine work:

- **Lambda** finds the active transfers and creates any cost export that's missing.
- **DynamoDB** records each relationship and every export created, so there's a history to check against.
- **S3** holds the exports. The names follow one convention, built from tags and the account ID.
- **SNS** emails the team when a relationship changes, from the first invitation to the final withdrawal. That grew into its own system, so [it has its own post](/index.php/2026/02/26/knowing-the-moment-a-billing-relationship-changes/).

New transfers start billing on the first of the month, so that's when the main run happens. One job finds the relationships that have just become active, and a second one creates their exports. If either job fails, the failed run lands in a queue and an alarm goes off, because a missed export on the first is a gap in the month's data.

It also has to work out what kind of transfer it's looking at. A reseller and a reseller's customer look similar, and the length of the transfer chain is what separates them.

## Part 2: one page instead of a script

At first, checking status meant opening CloudShell and running a script, one account at a time. Now it's a web page with a login, a table you can filter, and a button that downloads a spreadsheet.

The path of a request:

1. **CloudFront and S3** serve a static page.
2. **Cognito** signs the user in.
3. **API Gateway** checks the token.
4. **A Python Lambda** takes a short-lived role in all five accounts at the same time and reads the exports, billing views and DynamoDB tables.
5. The spreadsheet goes to S3 behind a link that lasts 10 minutes. The file is deleted after a week.

![The path of a request: browser, CloudFront page, Cognito sign-in, API Gateway token check, then a Lambda that reads five payer accounts at the same time and returns a link to a spreadsheet in S3.](/images/dashboard-request.svg)

It's all in Terraform, and it only ever reads. The page can't change anything in a billing account.

### The 29-second wall

API Gateway stops waiting for a Lambda after about 29 seconds, whatever timeout the Lambda itself has. The old script never had a limit. Run one account after another, it would have looked fine in a demo and timed out with real data.

So the accounts are read in parallel, and so are the calls inside each account. The Lambda also gives itself a budget of 22 seconds. If one account is slow, the page shows the other four and says which one is missing. A partial answer that admits it's partial beats an error page.

## Part 3: feeding Flexera

Flexera is the cost management tool. It needs three things for each bill: a role it can use, a bucket to read, and the folder where that account's report lands.

Two details took some digging:

- **It wanted the older report format.** The automation was making AWS's newer CUR 2.0 exports, which Flexera couldn't read for this. It needed the legacy Cost and Usage Report.
- **The console hides an option the API has.** The console page for legacy reports doesn't offer billing transfer views. The API accepts them. One dry run and one real test proved it, and then the rest could be scripted.

The scripts set up the bucket, its policy and the reports, then write the sheet Flexera needs to connect each bill. The same approach covered well over a hundred standalone accounts. The last manual step is registering each bill on the Flexera side, and that's what I'm automating next.

## How changes get out

The export automation ships through an AWS pipeline, with no outside tools:

**CodeCommit** holds the code. **CodePipeline** starts on a push and stops at a manual approval. **CodeBuild** then takes a role in each payer account and deploys the CloudFormation stack, one account after another. If any account fails, the run fails.

## The bug I learned most from

One month the automation created duplicate exports. The reports already existed under slightly different names, so the code decided they were missing and made them again. A few had a customer number of 0, because the tag hadn't been filled in yet.

Nothing was lost, but duplicate billing data is a bad thing to leave lying around. The fix had four parts:

1. **Match on the account, not the name.** Names drift. Account IDs don't.
2. **Add a mode that creates nothing.** It only records what already exists. I ran every account that way first.
3. **Preview before switching creation back on.** The preview had to say it would create zero new exports in all five accounts, and it did.
4. **Back up first, and use change sets.** I could read each change before it ran, and go back if I had to.

## What I'd tell someone starting this

- **Billing data is production data.** Treat a wrong export like a bad deploy.
- **Dry run by default.** The script should need an extra flag to change something, not to be safe.
- **Do one account, check it, then do the rest in parallel.**
- **Make every script safe to run twice.** Halfway through a long list, something will time out. [Here's how I write them](/index.php/2025/06/02/scripts-that-are-safe-to-run-twice/).
- **Watch storage rules on billing buckets.** An old lifecycle rule had moved some reports into archive storage, and they had to be restored before anything could read them.

FinOps gets talked about as dashboards and savings. A lot of it is this: making sure the numbers arrive, once, with the right name, every month.
