---
title: Knowing the moment a billing relationship changes
date: 2026-02-26
tags: aws, finops, billing, automation, eventbridge
---

AWS Billing Transfer lets one organisation pay the bill for another. When you do that for many resellers and their customers, relationships start and stop all the time. Someone sends an invitation, someone accepts, and months later someone withdraws.

Each of those needs a person to do something: raise an order, chase an answer or stop a bill. If nobody notices, the first sign is a wrong invoice.

So I built alerts for it, in each of the five payer accounts. This post is about the part that tells people. [The exports, the dashboard and Flexera](/index.php/2026/08/20/automating-aws-billing-transfer-dashboard-finops-and-flexera/) have their own post.

## What's worth an email

A relationship has more stages than "on" and "off":

| What happened | What the team does |
|---|---|
| Invitation sent | Wait for the answer |
| Invitation declined | Follow up with them |
| Invitation cancelled | Nothing to bill |
| **Accepted** | Raise the order, update the records |
| **Withdrawn before it started** | Cancel the order. There was never a bill |
| **Withdrawn after it started** | Close it off. There's a final bill to get right |

The last two look the same in AWS. For the team they're very different, so the alert compares the withdrawal time with the start date and says which one it is.

Renames are switched off. They happen, but nobody acts on them, and an email nobody acts on teaches people to ignore the next one.

## How it works

![A change to a billing relationship is recorded by CloudTrail, matched by two EventBridge rules and passed to a Lambda. The Lambda looks up the accounts through the Organizations API, then publishes to SNS, which emails the right country.](/images/billing-alerts.svg)

1. **CloudTrail** records the change.
2. **EventBridge** matches it. Nothing polls, so there's no waiting for the next scheduled check.
3. **Lambda** works out what happened and to whom.
4. **SNS** emails the team for that country.

It's one CloudFormation template, deployed unchanged in every payer account.

## Why it needs two rules

This is the part that's easy to miss. AWS reports these changes in two different shapes:

- **Service events** come from AWS itself, for things like an accepted transfer.
- **API calls** are recorded when someone presses the button or runs the command, for things like sending, declining or cancelling an invitation.

They have different `detail-type` values, so one simple rule won't catch both:

```yaml
ServiceEventsRule:
  Type: AWS::Events::Rule
  Properties:
    EventPattern:
      source: [aws.organizations]
      detail-type: ['AWS Service Event via CloudTrail']
      detail:
        eventName:
          - ResponsibilityTransferAccepted
          - ResponsibilityTransferTerminated

ApiCallsRule:
  Type: AWS::Events::Rule
  Properties:
    EventPattern:
      source: [aws.organizations]
      detail-type: ['AWS API Call via CloudTrail']
      detail:
        eventName:
          - InviteOrganizationToTransferResponsibility
          - DeclineHandshake
          - CancelHandshake
        errorCode:
          - exists: false
```

That's a shortened version. The `errorCode` line matters: without it, a failed attempt would send an email as if it had worked.

The two shapes overlap as well. An accepted transfer can appear as both a service event and an API call, so the Lambda ignores one of them. Two emails for one change looks like two changes.

There's one gap neither rule can fill. If an invitation simply expires, AWS doesn't record anything, so there's nothing to match. An "invitation sent" email that never gets a follow-up is the only clue.

## Making the email useful

"A transfer was accepted" isn't enough to act on. The event itself is mostly IDs, so the Lambda adds what a person needs:

- **Who's involved.** A reseller linking directly to us and a customer sitting under a reseller are different jobs. The accounts at each end of the transfer show which one it is.
- **The contact email** for each account, looked up through the Organizations API. If it can't be found, the email says so instead of leaving a gap.
- **When billing starts or ends.**
- **The next step**, in one line.

The subject line carries the country and the type of change, so it can be sorted without opening it.

## The alert that went to the wrong country

For a while, one country's alerts went to another country's team.

The code was fine. The email address was a box somebody filled in at each deployment, and one time it was filled in wrong. Nothing failed. The emails were sent and delivered, just to people who had no reason to expect them.

I could have corrected the address and moved on, but the box would still have been there. So I removed it. The template now holds a list of accounts and addresses, and picks the right one from the account it's running in:

```yaml
Mappings:
  AccountEmail:
    '111111111111': { Email: billing-a@example.com }
    '222222222222': { Email: billing-b@example.com }

Resources:
  AlertSubscription:
    Type: AWS::SNS::Subscription
    Properties:
      TopicArn: !Ref AlertTopic
      Protocol: email
      Endpoint: !FindInMap [AccountEmail, !Ref 'AWS::AccountId', Email]
```

If someone deploys it to an account that isn't on the list, it fails straight away. That's much better than quietly sending emails to the wrong place.

## What I'd tell someone building this

- **List the stages first, then write the rules.** It's easy to forget "declined" and "cancelled" if you start from the code.
- **Say what to do, not only what happened.**
- **Remove the box, not the typo.** If a value can be worked out, don't ask a person for it.
- **Check that CloudTrail is on in the right region.** These events come through it, and without it the rules sit there silently.
- **Confirm the email subscription.** SNS sends nothing until someone clicks the link in the first message.

The exports get the attention because they hold the numbers. But the alerts are what the team sees, and they're where the work starts.
