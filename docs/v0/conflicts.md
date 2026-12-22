# Conflicts and how we resolved them
 
The fact sheet was last reviewed on [2026-11-28 (line 4)](../../environment/facts/facts.md#L4). All conversation links below point to their exact lines in the ingest set.
 
## Contradictions
 
### 1. Starter plan seats
 
- Fact sheet says: 2 seats, [facts.md (line 13)](../../environment/facts/facts.md#L13), status confirmed.
- Other sources say:
  - [faq.md (line 10)](../../environment/docs/faq.md#L10) says: 3 seats (undated).
  - [C-0122 (line 105)](./ingest-set.jsonl#L105) says: 3 seats (2026-08-07).
  - [plans-and-credits.md (line 9)](../../environment/docs/plans-and-credits.md#L9) says: 2 seats (2026-09-01).
  - [team-seats.md (line 5)](../../environment/docs/team-seats.md#L5) says: 2 seats (undated).
  - [old-pricing.md (line 10)](../../environment/docs/old-pricing.md#L10) says: 2 seats (2026-06-15).
- Dates: The conversation is older than the fact sheet review. Two documents are undated.
- Type: Real contradiction.
 
**How we resolved it** (`plan.starter.seats`): 2 seats. The sources saying 3 are C-0122 and faq.md. C-0122 is from 2026-08-07, older than the fact sheet review (2026-11-28). faq.md is undated, so it may be older too. The fact sheet value is newer, so 2 stays.
 
### 2. Unused credit rollover
 
- Fact sheet says: Unused credits disappear at renewal, [facts.md (line 27)](../../environment/facts/facts.md#L27), status confirmed.
- Other sources say:
  - [C-0076 (line 70)](./ingest-set.jsonl#L70) says: Unused credits carry over and are added to next month's credits (2026-07-13).
  - [plans-and-credits.md (line 28)](../../environment/docs/plans-and-credits.md#L28) says: Unused credits do not carry over (2026-09-01).
  - [faq.md (line 13)](../../environment/docs/faq.md#L13) says: Credits reset at renewal (undated).
  - [old-pricing.md (line 15)](../../environment/docs/old-pricing.md#L15) says: Credits reset at renewal (2026-06-15).
- Dates: The July conversation falls between the June and September documents. The fact sheet review is newer.
- Type: Real contradiction.
 
**How we resolved it** (`credits.rollover`): Unused credits do not roll over; they reset at renewal. Only one source, C-0076 (2026-07-13, a support reply), says they roll over. Two sources are newer than it and say they reset: plans-and-credits.md (2026-09-01) and the fact sheet review (2026-11-28). So C-0076 was most likely a mistake by support.
 
### 3. Growth subscription price
 
- Fact sheet says: Growth costs $129/month, previously $99/month, [facts.md (line 9)](../../environment/facts/facts.md#L9), status confirmed.
- Other sources say:
  - [facts.md (line 12)](../../environment/facts/facts.md#L12) says: Existing customers keep $99 until their renewal after 2026-12-01, status confirmed.
  - [C-0181 (line 158)](./ingest-set.jsonl#L158) says: The customer's Growth renewal was $49 (2026-09-24).
  - [plans-and-credits.md (line 7)](../../environment/docs/plans-and-credits.md#L7) says: Growth costs $129/month (2026-09-01).
  - [old-pricing.md (line 8)](../../environment/docs/old-pricing.md#L8) says: Growth costs $99/month (2026-06-15).
  - [faq.md (line 4)](../../environment/docs/faq.md#L4) says: Growth costs $129/month (undated).
  - [billing-and-invoices.md (line 19)](../../environment/docs/billing-and-invoices.md#L19) says: Growth changed from $99 to $129 (undated).
- Dates: The $49 conversation came after the September price change and before the November fact sheet review.
- Type: Real contradiction.
 
**How we resolved it** (`plan.growth.price`): $129/month. The fact sheet is the newest source (2026-11-28) and is confirmed. plans-and-credits.md (2026-09-01) and faq.md (undated) also say $129, and billing-and-invoices.md confirms the change from $99 to $129. old-pricing.md (2026-06-15) is just the old price. Existing customers keep $99 until their renewal after 2026-12-01. C-0181 says $49, but I think Starter was mistakenly written as Growth. Conversations from June–August 2026 that say $99 are also the old price.
 
### 4. Refund processing time
 
- Fact sheet says: 5–10 business days after approval, [facts.md (line 42)](../../environment/facts/facts.md#L42), status confirmed.
- Other sources say:
  - [billing-and-invoices.md (line 27)](../../environment/docs/billing-and-invoices.md#L27) says: 5–10 business days after approval (undated).
  - [C-0162 (line 140)](./ingest-set.jsonl#L140), [C-0187 (line 164)](./ingest-set.jsonl#L164), [C-0292 (line 242)](./ingest-set.jsonl#L242) say: Refund within 3 days (2026-09-09, 2026-09-30, 2026-11-24).
  - [C-0162 (line 140)](./ingest-set.jsonl#L140) and [C-0292 (line 242)](./ingest-set.jsonl#L242) also say: Tara stated 5–10 business days in the same conversations (September–November 2026).
- Dates: All three conversations came before the fact sheet review.
- Type: Real contradiction.
 
**How we resolved it** (`refund.processing_time`): 5–10 business days after approval. The fact sheet is the newest source (2026-11-28) and is confirmed. billing-and-invoices.md (undated) says the same. Only C-0162 (2026-09-09), C-0187 (2026-09-30) and C-0292 (2026-11-24) say 3 days, and all are older than the fact sheet review. In C-0162 and C-0292, Tara also says 5–10 business days. So 3 days was most likely a human mistake.
 
### 5. Refund approval authority
 
- Fact sheet says: Only Ops can approve refunds. Support cannot promise them, [facts.md (line 43)](../../environment/facts/facts.md#L43), status confirmed.
- Other sources say:
  - [internal/ops-notes.md (line 30)](../../environment/docs/internal/ops-notes.md#L30) says: Never promise a refund or a date (2026-08-19).
  - [billing-and-invoices.md (line 27)](../../environment/docs/billing-and-invoices.md#L27) says: Ops approves refunds (undated).
  - [faq.md (line 28)](../../environment/docs/faq.md#L28) says: Ops approves refunds (undated).
  - [C-0162 (line 140)](./ingest-set.jsonl#L140) and [C-0187 (line 164)](./ingest-set.jsonl#L164) say: Meera promised refunds before Tara approved them (2026-09-09 and 2026-09-30).
  - [C-0187 (line 164)](./ingest-set.jsonl#L164) also says: Tara refused the refund Meera had promised (2026-09-30).
- Dates: Both promises happened after the August Ops document and before the November fact sheet review.
- Type: Real contradiction.
 
**How we resolved it** (`refund.approval_authority`): Only Ops can approve refunds; Support cannot promise them. The fact sheet is the newest source (2026-11-28) and is confirmed. billing-and-invoices.md and faq.md (both undated) also say Ops approves refunds, and internal/ops-notes.md (2026-08-19) says never promise a refund or a date. In C-0162 (2026-09-09) and C-0187 (2026-09-30), Meera promised refunds before Tara approved them, and in C-0187 Tara refused it. So the promises were Meera's mistake, not a different rule. She was probably under pressure, or had seen Tara approve similar refunds and assumed it would happen again.
 
### 6. Monthly refund eligibility
 
- Fact sheet says: First monthly charge within 7 days and fewer than 100 credits used, [facts.md (line 40)](../../environment/facts/facts.md#L40), status confirmed.
- Other sources say:
  - [billing-and-invoices.md (line 24)](../../environment/docs/billing-and-invoices.md#L24) says: First monthly charge within 7 days and fewer than 100 credits used (undated).
  - [C-0187 (line 164)](./ingest-set.jsonl#L164) says: Meera promised a refund 11 days after the charge (2026-09-30).
  - [C-0187 (line 164)](./ingest-set.jsonl#L164) also says: Tara refused because the 7-day window had passed (2026-09-30).
- Dates: Both replies happened in the same conversation before the fact sheet review.
- Type: Real contradiction.
 
**How we resolved it** (`refund.monthly_eligibility`): First monthly charge, within 7 days, and fewer than 100 credits used. The fact sheet is the newest source (2026-11-28) and is confirmed. billing-and-invoices.md (undated) says the same. Only Meera in C-0187 (2026-09-30) went against it, promising a refund 11 days after the charge. In the same conversation, Tara followed the rule and refused because the 7-day window had passed. So it was most likely Meera's mistake; maybe she forgot the rule.
 
### 7. Free trial length
 
- Fact sheet says: 7 days, previously 14 days, [facts.md (line 35)](../../environment/facts/facts.md#L35), status confirmed.
- Other sources say:
  - [getting-started.md (line 7)](../../environment/docs/getting-started.md#L7) says: 14 days (2026-06-10).
  - [old-pricing.md (line 13)](../../environment/docs/old-pricing.md#L13) says: 14 days (2026-06-15).
  - [faq.md (line 7)](../../environment/docs/faq.md#L7) says: 7 days (undated).
  - [trial.md (line 5)](../../environment/docs/trial.md#L5) says: 7 days (2026-08-01).
  - [C-0001 (line 1)](./ingest-set.jsonl#L1), [C-0055 (line 49)](./ingest-set.jsonl#L49), [C-0071 (line 64)](./ingest-set.jsonl#L64), [C-0082 (line 75)](./ingest-set.jsonl#L75), [C-0101 (line 89)](./ingest-set.jsonl#L89) say: 14 days (June–July 2026).
- Dates: All 14-day statements came before the change on [2026-08-01 (line 3)](../../environment/docs/trial.md#L3).
- Type: Old value that changed.
 
**How we resolved it** (`trial.length_days`): 7 days, previously 14. The policy changed on 2026-08-01. The fact sheet (2026-11-28, confirmed), trial.md (2026-08-01) and faq.md (undated) all say 7. getting-started.md (2026-06-10), old-pricing.md (2026-06-15) and five conversations from June–July 2026 say 14. All are older than the change, so 14 is the old value. Trials already running on 2026-08-01 were not affected.
 
### 8. Growth price change
 
- Fact sheet says: Growth changed from $99 to $129/month on 2026-09-01, [facts.md (line 9)](../../environment/facts/facts.md#L9), status confirmed.
- Other sources say:
  - [facts.md (line 12)](../../environment/facts/facts.md#L12) says: Existing customers keep $99 until their renewal after 2026-12-01, status confirmed.
  - [old-pricing.md (line 8)](../../environment/docs/old-pricing.md#L8) says: $99/month (2026-06-15).
  - [plans-and-credits.md (line 7)](../../environment/docs/plans-and-credits.md#L7) says: $129/month (2026-09-01).
  - [faq.md (line 4)](../../environment/docs/faq.md#L4) says: $129/month (undated).
  - [billing-and-invoices.md (line 19)](../../environment/docs/billing-and-invoices.md#L19) says: $129 for new customers, with the existing-customer exception (undated).
  - [C-0014 (line 12)](./ingest-set.jsonl#L12), [C-0029 (line 27)](./ingest-set.jsonl#L27), [C-0040 (line 36)](./ingest-set.jsonl#L36), [C-0061 (line 56)](./ingest-set.jsonl#L56), [C-0073 (line 67)](./ingest-set.jsonl#L67), [C-0085 (line 79)](./ingest-set.jsonl#L79), [C-0106 (line 91)](./ingest-set.jsonl#L91), [C-0120 (line 104)](./ingest-set.jsonl#L104), [C-0135 (line 118)](./ingest-set.jsonl#L118), [C-0141 (line 126)](./ingest-set.jsonl#L126) say: $99/month (June–August 2026).
  - [C-0061 (line 56)](./ingest-set.jsonl#L56) says: $990/year (2026-07-05).
  - [C-0222 (line 191)](./ingest-set.jsonl#L191) says: $129/month (2026-10-19).
  - [C-0223 (line 189)](./ingest-set.jsonl#L189) says: $1,290/year (2026-10-19).
  - [C-0036 (line 31)](./ingest-set.jsonl#L31), [C-0139 (line 121)](./ingest-set.jsonl#L121), [C-0244 (line 207)](./ingest-set.jsonl#L207) say: Existing customers keep $99 until renewal after 1 December (June–October 2026).
- Dates: The standard $99 replies came before September. The standard $129 replies came afterward.
- Type: Old value that changed.
 
**How we resolved it** (`plan.growth.price`): Same decision as number 3. $129 is the current price and $99 is the old one. Existing customers keep $99 until their renewal after 2026-12-01.
 
### 9. Monthly renewal refunds
 
- Fact sheet says: No refunds on later monthly charges, [facts.md (line 40)](../../environment/facts/facts.md#L40), status confirmed.
- Other sources say:
  - [billing-and-invoices.md (line 25)](../../environment/docs/billing-and-invoices.md#L25) says: Later monthly charges are not refunded (undated).
  - [C-0083 (line 76)](./ingest-set.jsonl#L76) says: Tara approved a $99 renewal refund as a one-off exception (2026-07-15).
  - [C-0287 (line 240)](./ingest-set.jsonl#L240) says: Tara approved a $129 renewal refund as a one-off exception (2026-11-21).
- Dates: Both exceptions happened before the fact sheet review.
- Type: Staff exception.
 
**How we resolved it** (`refund.monthly_renewal`): No refunds on later monthly charges. The fact sheet (2026-11-28, confirmed) and billing-and-invoices.md (undated) both say this. Tara approved renewal refunds in C-0083 (2026-07-15) and C-0287 (2026-11-21), but both were one-off exceptions, so the rule stays.
 
### 10. Workspace ownership transfer
 
- Fact sheet says: Only the current Owner can transfer ownership, [facts.md (line 85)](../../environment/facts/facts.md#L85), status confirmed.
- Other sources say:
  - [team-seats.md (line 15)](../../environment/docs/team-seats.md#L15) says: Only the current Owner can transfer ownership (undated).
  - [C-0041 (line 35)](./ingest-set.jsonl#L35), [C-0045 (line 39)](./ingest-set.jsonl#L39), [C-0241 (line 205)](./ingest-set.jsonl#L205) say: Ops can manually transfer ownership when the previous Owner has left (June–October 2026).
- Dates: All three conversations came before the fact sheet review. The team document is undated.
- Type: Staff exception.
 
**How we resolved it** (`workspace.ownership_transfer`): Only the current Owner can transfer ownership. The fact sheet (2026-11-28, confirmed) and team-seats.md (undated) both say this. C-0041, C-0045 and C-0241 (June–October 2026) say Ops can transfer it manually when the Owner has left. This is an edge case, not a contradiction, so the rule stays.
 
### 11. Account deletion permission
 
- Fact sheet says: The Owner requests deletion and support completes it within 30 days, [facts.md (line 93)](../../environment/facts/facts.md#L93), status confirmed.
- Other sources say:
  - [account-and-data.md (line 4)](../../environment/docs/account-and-data.md#L4) says: The Owner must request deletion (undated).
  - [C-0059 (line 53)](./ingest-set.jsonl#L53) says: Only the Owner can request deletion (2026-07-03).
  - [C-0059 (line 53)](./ingest-set.jsonl#L53) also says: Tara can accept a verified written request from the company when the Owner has left (2026-07-03).
- Dates: Both statements came from the same July conversation before the fact sheet review.
- Type: Staff exception.
 
**How we resolved it** (`account.deletion`): The Owner requests deletion, and support completes it within 30 days. The fact sheet (2026-11-28, confirmed), account-and-data.md (undated) and C-0059 (2026-07-03) all say the Owner must request it. C-0059 also says Tara can accept a verified written request from the company when the Owner has left. This is an edge case, not a contradiction, so the rule stays.
 
### 12. Past invoice changes
 
- Fact sheet says: New company details appear only on future invoices, [facts.md (line 45)](../../environment/facts/facts.md#L45), status confirmed.
- Other sources say:
  - [facts.md (line 46)](../../environment/facts/facts.md#L46) says: Ops can reissue invoices from the current quarter, status unconfirmed.
  - [billing-and-invoices.md (line 6)](../../environment/docs/billing-and-invoices.md#L6) says: Changes apply to invoices issued after saving (undated).
  - [C-0093 (line 83)](./ingest-set.jsonl#L83) and [C-0104 (line 92)](./ingest-set.jsonl#L92) say: Tara decides whether to reissue past invoices individually (2026-07-21 and 2026-07-29).
  - [C-0175 (line 151)](./ingest-set.jsonl#L151) says: Tara reissued the September invoice with updated details (2026-09-18).
  - [C-0251 (line 212)](./ingest-set.jsonl#L212) says: Old invoices do not change automatically, and reissuing is not guaranteed (2026-11-03).
  - [C-0278 (line 234)](./ingest-set.jsonl#L234) says: Tara reissued the October invoice with updated company details and VAT number (2026-11-18).
- Dates: All conversations came before the fact sheet review. The quarter restriction remains unconfirmed.
- Type: Staff exception.
 
**How we resolved it** (`invoice.past_changes`): billing.tax_id and billing.reissue_invoice look opposite, but both are true. Automatically, new company details appear only on future invoices; old ones don't change (billing-and-invoices.md). By hand, Tara can reissue an invoice from the current quarter if the customer asks, as she did in C-0175 (2026-09-18) and C-0278 (2026-11-18), but she never guarantees it. So this is an edge case, not a contradiction. So I changed billing.reissue_invoice from unconfirmed to confirmed and added that it is never guaranteed.
 
### 13. Guaranteed resolution dates
 
- Fact sheet says: Support cannot promise refunds, [facts.md (line 43)](../../environment/facts/facts.md#L43), status confirmed. No separate rule covers guaranteed fix dates.
- Other sources say:
  - [internal/ops-notes.md (line 30)](../../environment/docs/internal/ops-notes.md#L30) says: Never promise a refund or a date (2026-08-19).
  - [C-0089 (line 80)](./ingest-set.jsonl#L80) and [C-0094 (line 84)](./ingest-set.jsonl#L84) say: The bug is guaranteed to be fixed by Friday (2026-07-19 and 2026-07-22).
  - [C-0153 (line 133)](./ingest-set.jsonl#L133) says: The customer's account is guaranteed to be working again by Friday (2026-09-05).
- Dates: Two promises came before the August Ops document and one came afterward.
- Type: Real contradiction.
 
**How we resolved it** (`support.fix_dates`): Never promise a fix date. The fact sheet has no rule about this, but internal/ops-notes.md (2026-08-19) says never promise a refund or a date. In C-0089 (2026-07-19), C-0094 (2026-07-22) and C-0153 (2026-09-05), support guaranteed a fix by Friday. This was a human mistake: people don't always have every rule in mind, or the team may have given support an ambitious date and they passed it on (my guess, not checked yet).
 
### 14. Sender health information
 
- Fact sheet says: Sender statuses are connected, disconnected, rate_limited and needs_reauth, [facts.md (line 52)](../../environment/facts/facts.md#L52), status confirmed. It does not specify where to check them.
- Other sources say:
  - [internal/ops-notes.md (line 15)](../../environment/docs/internal/ops-notes.md#L15) says: Check senders.status to determine sender health (2026-08-19).
  - [troubleshooting-campaign-not-sending.md (line 8)](../../environment/docs/troubleshooting-campaign-not-sending.md#L8) says: Check the sender's status badge (undated).
  - [C-0194 (line 168)](./ingest-set.jsonl#L168), [C-0204 (line 176)](./ingest-set.jsonl#L176), [C-0210 (line 182)](./ingest-set.jsonl#L182), [C-0215 (line 186)](./ingest-set.jsonl#L186), [C-0219 (line 190)](./ingest-set.jsonl#L190), [C-0256 (line 217)](./ingest-set.jsonl#L217), [C-0264 (line 222)](./ingest-set.jsonl#L222), [C-0282 (line 238)](./ingest-set.jsonl#L238), [C-0297 (line 248)](./ingest-set.jsonl#L248) say: The status field stopped updating or became unreliable after the October migration (October–November 2026).
  - [C-0215 (line 186)](./ingest-set.jsonl#L186) says: The worker log shows the actual sender status (2026-10-16).
- Dates: The Ops document was written before the reported problem began on 2026-10-01. All nine reports came afterward.
- Type: Bug report.
 
**How we resolved it** (`sender.health_check`): Check the worker log for the actual sender status, not senders.status. internal/ops-notes.md (2026-08-19) says to use senders.status, but that was written before the problem began on 2026-10-01. Nine newer conversations (October–November 2026) say the field stopped updating or became unreliable after the October migration, so the ops-notes instruction is outdated. One of them, C-0215 (2026-10-16), says the worker log shows the actual status, and no source says otherwise. That conversation was solved, but I haven't checked whether the worker log was what fixed it. The four statuses in the fact sheet (2026-11-28, confirmed) stay the same.
 
## Unconfirmed facts
 
| Line | What it says | Owner |
|---|---|---|
| [facts.md (line 29)](../../environment/facts/facts.md#L29) | Extra credits bought through a top-up expire after 90 days. | Tara |
| [facts.md (line 46)](../../environment/facts/facts.md#L46) | Ops can reissue past invoices with new company details if they are from the current quarter. | Tara |
| [facts.md (line 63)](../../environment/facts/facts.md#L63) | Sending emails in each lead's own timezone is coming in Q1 2027. | Kabir |
| [facts.md (line 83)](../../environment/facts/facts.md#L83) | Each API key allows 60 requests per minute. | Rohan |
| [facts.md (line 90)](../../environment/facts/facts.md#L90) | Agency customers receive their first support reply within 4 business hours. | Meera |
| [facts.md (line 92)](../../environment/facts/facts.md#L92) | Workspace data is kept for 90 days after cancellation and then deleted. | Kabir |
| [facts.md (line 95)](../../environment/facts/facts.md#L95) | Sales Navigator can import up to 2,500 leads per search. | Kabir |
| [facts.md (line 96)](../../environment/facts/facts.md#L96) | Agency customers get a client portal with their own branding. | Kabir |
| [facts.md (line 97)](../../environment/facts/facts.md#L97) | Referred customers get 20% off their first 3 months. | Tara |
 
### How we resolved them
 
- **`credits.topup_expiry`** (line 29): Left unconfirmed. Only Tara said 90 days, on Slack in August 2026, and nothing else mentions how long top-up credits last. Ask Tara.
- **`billing.reissue_invoice`** (line 46): Confirmed, and reworded to say Tara decides case by case and it is never guaranteed. She reissued current-quarter invoices in C-0175 and C-0278. See number 12.
- **`hours.lead_timezone`** (line 63): Left unconfirmed. Only Kabir said Q1 2027, on a call in October 2026, and nothing else mentions the date. The feature is not available today. Workaround: split leads by region into separate campaigns, each with its own timezone (working-hours.md, C-0043, C-0044). Ask Kabir about the date.
- **`api.rate_limit`** (line 83): Left unconfirmed. Only Rohan said 60 requests per minute, on Slack in September 2026, and nothing else mentions a limit. integrations.md covers API keys but gives no number. Ask Rohan.
- **`support.agency_sla`** (line 90): Left unconfirmed. Only a sales deck from June 2026 says 4 business hours for Agency, and nothing else mentions it. The confirmed rule is a first reply within 1 business day (getting-started.md), with no separate time for Agency. Ask Meera.
- **`data.retention_after_cancel`** (line 92): Left unconfirmed. Only Kabir said 90 days, on Slack in July 2026, and nothing else confirms it. The risk is high: if it is wrong, a customer could lose their data. The 90 days in ops-notes.md is for system logs, and the 30 days in account-and-data.md is for deletion requests, so neither proves it. Safe advice from past replies: export leads and activity as CSV before cancelling (C-0123, C-0159, C-0251). Ask Kabir.
- **`linkedin.salesnav_import`** (line 95): Left unconfirmed. Only Kabir said it, on a call in August 2026. Nothing else mentions importing Sales Navigator searches or a 2,500-lead limit. Four conversations mention Sales Navigator (C-0111, C-0131, C-0173, C-0231), but only about InMail and invite limits. Ask Kabir.
- **`agency.white_label`** (line 96): Left unconfirmed. Only a sales deck from June 2026 mentions a white-label client portal for Agency. Nothing in the 19 documents or 250 conversations does. Ask Kabir.
- **`referral.discount`** (line 97): Left unconfirmed. Only Meera said 20% off for 3 months, on Slack in June 2026. Tara, who decides discounts, said she can't confirm it in C-0007, C-0019, C-0046 and C-0182 (June–September 2026). Ask Tara.
 

# Every decision that we took to resolve it in one place 

## Decisions (reviewed 2026-12-22)

- plan.starter.seats : 2 seats. The sources saying 3 are C-0122 and faq.md.
  C-0122 is from 2026-08-07, older than the fact sheet review (2026-11-28). faq.md is
  undated, so it may be older too. The fact sheet value is newer, so 2 stays.

- credits.rollover: Unused credits do not roll over; they reset at renewal. Only one
  source, C-0076 (2026-07-13, a support reply), says they roll over. Two sources are
  newer than it and say they reset: plans-and-credits.md (2026-09-01) and the fact sheet
  review (2026-11-28). So C-0076 was most likely a mistake by support.

- plan.growth.price: $129/month. The fact sheet is the newest source
  (2026-11-28) and is confirmed. plans-and-credits.md (2026-09-01) and
  faq.md (undated) also say $129, and billing-and-invoices.md confirms the
  change from $99 to $129. old-pricing.md (2026-06-15) is just the old
  price. Existing customers keep $99 until their renewal after 2026-12-01.
  C-0181 says $49, but I think Starter was mistakenly written as Growth.
  Conversations from June–August 2026 that say $99 are also the old price.

- refund.processing_time: 5–10 business days after approval. The fact sheet
  is the newest source (2026-11-28) and is confirmed.
  billing-and-invoices.md (undated) says the same. Only C-0162
  (2026-09-09), C-0187 (2026-09-30) and C-0292 (2026-11-24) say 3 days, and
  all are older than the fact sheet review. In C-0162 and C-0292, Tara also
  says 5–10 business days. So 3 days was most likely a human mistake.

- refund.approval_authority: Only Ops can approve refunds; Support cannot
  promise them. The fact sheet is the newest source (2026-11-28) and is
  confirmed. billing-and-invoices.md and faq.md (both undated) also say Ops
  approves refunds, and internal/ops-notes.md (2026-08-19) says never
  promise a refund or a date. In C-0162 (2026-09-09) and C-0187
  (2026-09-30), Meera promised refunds before Tara approved them, and in
  C-0187 Tara refused it. So the promises were Meera's mistake, not a
  different rule. She was probably under pressure, or had seen Tara approve
  similar refunds and assumed it would happen again.

- refund.monthly_eligibility: First monthly charge, within 7 days, and
  fewer than 100 credits used. The fact sheet is the newest source
  (2026-11-28) and is confirmed. billing-and-invoices.md (undated) says the
  same. Only Meera in C-0187 (2026-09-30) went against it, promising a
  refund 11 days after the charge. In the same conversation, Tara followed
  the rule and refused because the 7-day window had passed. So it was most
  likely Meera's mistake; maybe she forgot the rule.

- workspace.ownership_transfer: Only the current Owner can transfer
  ownership. The fact sheet (2026-11-28, confirmed) and team-seats.md
  (undated) both say this. C-0041, C-0045 and C-0241 (June–October 2026) say
  Ops can transfer it manually when the Owner has left. This is an edge
  case, not a contradiction, so the rule stays.

- account.deletion: The Owner requests deletion, and support completes it
  within 30 days. The fact sheet (2026-11-28, confirmed),
  account-and-data.md (undated) and C-0059 (2026-07-03) all say the Owner
  must request it. C-0059 also says Tara can accept a verified written
  request from the company when the Owner has left. This is an edge case,
  not a contradiction, so the rule stays.

- support.fix_dates: Never promise a fix date. The fact sheet has no rule
  about this, but internal/ops-notes.md (2026-08-19) says never promise a
  refund or a date. In C-0089 (2026-07-19), C-0094 (2026-07-22) and C-0153
  (2026-09-05), support guaranteed a fix by Friday. This was a human
  mistake: people don't always have every rule in mind, or the team may have
  given support an ambitious date and they passed it on (my guess, not
  checked yet).

- invoice.past_changes: billing.tax_id and billing.reissue_invoice look
  opposite, but both are true. Automatically, new company details appear only
  on future invoices; old ones don't change (billing-and-invoices.md). By
  hand, Tara can reissue an invoice from the current quarter if the customer
  asks, as she did in C-0175 (2026-09-18) and C-0278 (2026-11-18), but she
  never guarantees it. So this is an edge case, not a contradiction.
  So I changed billing.reissue_invoice from unconfirmed to confirmed and
  added that it is never guaranteed.

- sender.health_check: Check the worker log for the actual sender status, not
  senders.status. internal/ops-notes.md (2026-08-19) says to use
  senders.status, but that was written before the problem began on
  2026-10-01. Nine newer conversations (October–November 2026) say the field
  stopped updating or became unreliable after the October migration, so the
  ops-notes instruction is outdated. One of them, C-0215 (2026-10-16), says
  the worker log shows the actual status, and no source says otherwise. That
  conversation was solved, but I haven't checked whether the worker log was
  what fixed it. The four statuses in the fact sheet (2026-11-28, confirmed)
  stay the same.

- trial.length_days: 7 days, previously 14. The policy changed on 2026-08-01.
  The fact sheet (2026-11-28, confirmed), trial.md (2026-08-01) and faq.md
  (undated) all say 7. getting-started.md (2026-06-10), old-pricing.md
  (2026-06-15) and five conversations from June–July 2026 say 14. All are
  older than the change, so 14 is the old value. Trials already running on
  2026-08-01 were not affected.

- refund.monthly_renewal: No refunds on later monthly charges. The fact
  sheet (2026-11-28, confirmed) and billing-and-invoices.md (undated) both
  say this. Tara approved renewal refunds in C-0083 (2026-07-15) and C-0287
  (2026-11-21), but both were one-off exceptions, so the rule stays.

- hours.lead_timezone: Left unconfirmed. Only Kabir said Q1 2027, on a call
  in October 2026, and nothing else mentions the date. The feature is not
  available today. Workaround: split leads by region into separate campaigns,
  each with its own timezone (working-hours.md, C-0043, C-0044). Ask Kabir
  about the date.

- credits.topup_expiry: Left unconfirmed. Only Tara said 90 days, on Slack in
  August 2026, and nothing else mentions how long top-up credits last. Ask
  Tara.

- api.rate_limit: Left unconfirmed. Only Rohan said 60 requests per minute,
  on Slack in September 2026, and nothing else mentions a limit.
  integrations.md covers API keys but gives no number. Ask Rohan.

- support.agency_sla: Left unconfirmed. Only a sales deck from June 2026
  says 4 business hours for Agency, and nothing else mentions it. The
  confirmed rule is a first reply within 1 business day
  (getting-started.md), with no separate time for Agency. Ask Meera.

- data.retention_after_cancel: Left unconfirmed. Only Kabir said 90 days, on
  Slack in July 2026, and nothing else confirms it. The risk is high: if it
  is wrong, a customer could lose their data. The 90 days in ops-notes.md is
  for system logs, and the 30 days in account-and-data.md is for deletion
  requests, so neither proves it. Safe advice from past replies: export leads
  and activity as CSV before cancelling (C-0123, C-0159, C-0251). Ask Kabir.

- linkedin.salesnav_import: Left unconfirmed. Only Kabir said it, on a call
  in August 2026. Nothing else mentions importing Sales Navigator searches
  or a 2,500-lead limit. Four conversations mention Sales Navigator (C-0111,
  C-0131, C-0173, C-0231), but only about InMail and invite limits. Ask
  Kabir.

- agency.white_label: Left unconfirmed. Only a sales deck from June 2026
  mentions a white-label client portal for Agency. Nothing in the 19
  documents or 250 conversations does. Ask Kabir.

- referral.discount: Left unconfirmed. Only Meera said 20% off for 3 months,
  on Slack in June 2026. Tara, who decides discounts, said she can't confirm
  it in C-0007, C-0019, C-0046 and C-0182 (June–September 2026). Ask Tara.