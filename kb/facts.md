# Larkline facts sheet
 
Owner: Kabir for product rows, Tara for billing rows. Reviewed by: Parteek Saini, 2026-12-22.
 
Prices, limits and policies. One row per fact. Only rows with status `confirmed` are safe to tell a customer.
`unconfirmed` means somebody said it once and nobody has checked it. Last reviewed 2026-11-28 by Meera.
 
| key | value | status | source | owner | note |
|---|---|---|---|---|---|
| plan.starter.price | $49 per month | confirmed | docs/plans-and-credits.md | Tara | |
| plan.growth.price | $129 per month (was $99 until 2026-09-01) | confirmed | docs/plans-and-credits.md | Tara | $129/month. $99 in old-pricing.md and the June–August 2026 conversations is the old price. Existing customers keep $99 until their renewal after 2026-12-01. C-0181 says $49, but I think Starter was mistakenly written as Growth. |
| plan.agency.price | $349 per month | confirmed | docs/plans-and-credits.md | Tara | |
| plan.annual_discount | Annual billing = 2 months free (pay for 10, get 12) | confirmed | docs/plans-and-credits.md | Tara | |
| plan.growth.price_change_existing | Growth customers who subscribed before 2026-09-01 keep $99 until their renewal after 2026-12-01 | confirmed | docs/billing-and-invoices.md | Tara | |
| plan.starter.seats | 2 seats included | confirmed | docs/plans-and-credits.md | Kabir | 2 seats. C-0122 and faq.md say 3, but C-0122 is older than the fact sheet review and faq.md is undated, so it may be older too. The fact sheet is newer, so 2 stays. |
| plan.growth.seats | 5 seats included | confirmed | docs/plans-and-credits.md | Kabir | |
| plan.agency.seats | 15 seats included | confirmed | docs/plans-and-credits.md | Kabir | |
| plan.extra_seat_price | $25 per extra seat per month, Growth and Agency only (Starter cannot add seats) | confirmed | docs/team-seats.md | Tara | |
| plan.starter.credits | 1,000 credits per month | confirmed | docs/plans-and-credits.md | Kabir | |
| plan.growth.credits | 5,000 credits per month | confirmed | docs/plans-and-credits.md | Kabir | |
| plan.agency.credits | 20,000 credits per month | confirmed | docs/plans-and-credits.md | Kabir | |
| plan.starter.senders_max | 2 senders | confirmed | docs/plans-and-credits.md | Kabir | |
| plan.growth.senders_max | 10 senders | confirmed | docs/plans-and-credits.md | Kabir | |
| plan.agency.senders_max | 50 senders | confirmed | docs/plans-and-credits.md | Kabir | |
| plan.agency.client_workspaces | Agency can create up to 10 client workspaces under one bill | confirmed | docs/plans-and-credits.md | Kabir | |
| plan.upgrade_timing | Upgrades apply immediately; you pay the prorated difference | confirmed | docs/billing-and-invoices.md | Tara | |
| plan.downgrade_timing | Downgrades apply at the end of the current billing period | confirmed | docs/billing-and-invoices.md | Tara | |
| plan.cancel | Cancel in Settings > Billing > Cancel plan; the plan stays active until the period ends | confirmed | docs/billing-and-invoices.md | Tara | |
| credits.rollover | Unused credits do NOT roll over; the balance resets to the plan amount at renewal | confirmed | docs/plans-and-credits.md | Kabir | Unused credits do not roll over; they reset at renewal. Only C-0076 says they roll over. Two newer sources say they reset, so C-0076 was most likely a mistake by support. |
| credits.topup_price | Top-up: $20 per 1,000 credits, any plan | confirmed | docs/plans-and-credits.md | Tara | |
| credits.topup_expiry | Top-up credits stay valid for 90 days | unconfirmed | Slack thread 2026-08, Tara | Tara | Left unconfirmed. Only Tara said 90 days, and nothing else mentions how long top-up credits last. Ask Tara. |
| credits.cost_email | 1 credit per email sent | confirmed | docs/plans-and-credits.md | Kabir | |
| credits.cost_linkedin_invite | 2 credits per LinkedIn connection invite | confirmed | docs/plans-and-credits.md | Kabir | |
| credits.cost_linkedin_message | 1 credit per LinkedIn message | confirmed | docs/plans-and-credits.md | Kabir | |
| credits.cost_enrichment | 3 credits per email found by enrichment (nothing charged if not found) | confirmed | docs/plans-and-credits.md | Kabir | |
| credits.zero_behaviour | At 0 credits every running campaign pauses with reason out_of_credits; it resumes after a top-up or renewal, but you must press Resume | confirmed | docs/campaign-statuses.md | Kabir | |
| trial.length_days | 7 days (was 14 days until 2026-08-01) | confirmed | docs/trial.md | Tara | 7 days, previously 14. The policy changed on 2026-08-01. All sources saying 14 are older than the change, so 14 is the old value. Trials already running on 2026-08-01 were not affected. |
| trial.credits | 200 credits during the trial | confirmed | docs/trial.md | Kabir | |
| trial.card_required | No card needed to start the trial | confirmed | docs/trial.md | Tara | |
| trial.extension | Ops can extend a trial once by 7 days, on request | confirmed | docs/trial.md | Tara | |
| trial.end_behaviour | When the trial ends without a plan, the subscription becomes expired and campaigns pause with reason subscription_inactive | confirmed | docs/trial.md | Kabir | |
| refund.monthly | First monthly charge is refundable within 7 days if fewer than 100 credits were used; later monthly charges are not refunded | confirmed | docs/billing-and-invoices.md | Tara | First monthly charge: within 7 days and fewer than 100 credits used. In C-0187 Meera promised a refund 11 days after the charge, but Tara refused it, so it was most likely Meera's mistake. Later monthly charges: no refunds. Tara approved renewal refunds in C-0083 and C-0287, but both were one-off exceptions, so the rule stays. |
| refund.annual | Annual plans: prorated refund if asked within 30 days of the charge | confirmed | docs/billing-and-invoices.md | Tara | |
| refund.processing_time | Refunds take 5 to 10 business days to show on the card, after Ops approves | confirmed | docs/billing-and-invoices.md | Tara | 5–10 business days after approval. Only C-0162, C-0187 and C-0292 say 3 days, and all are older than the fact sheet review. So 3 days was most likely a human mistake. |
| refund.who_approves | Only Ops (Tara) approves refunds; support cannot promise one | confirmed | docs/internal/ops-notes.md | Tara | Only Ops can approve refunds; Support cannot promise them. In C-0162 and C-0187 Meera promised refunds before Tara approved them. That was Meera's mistake, not a different rule. |
| billing.invoice_location | Settings > Billing > Invoices, PDF download | confirmed | docs/billing-and-invoices.md | Tara | |
| billing.tax_id | Add VAT or tax ID in Settings > Billing > Company details; it only appears on invoices issued after you add it | confirmed | docs/billing-and-invoices.md | Tara | |
| billing.reissue_invoice | Ops (Tara) can reissue an invoice from the current quarter with new company details; she decides case by case and it is never guaranteed | confirmed | C-0093, C-0104, C-0175, C-0251, C-0278 | Tara | Looks opposite to billing.tax_id, but both are true. Automatically, new company details appear only on future invoices. By hand, Tara can reissue one from the current quarter if the customer asks (C-0175, C-0278), but she never guarantees it. Edge case, not a contradiction. Changed from unconfirmed to confirmed. |
| billing.payment_methods | Visa, Mastercard, Amex. Bank transfer only for Agency annual | confirmed | docs/billing-and-invoices.md | Tara | |
| billing.currency | Prices and charges are in USD only | confirmed | docs/billing-and-invoices.md | Tara | |
| billing.failed_payment_grace | 3 days grace after a failed charge, then status past_due and campaigns pause with reason subscription_inactive | confirmed | docs/billing-and-invoices.md | Tara | |
| senders.supported_mailboxes | Google Workspace and Microsoft 365 by OAuth, any other provider by SMTP + IMAP | confirmed | docs/senders.md | Kabir | |
| senders.smtp_app_password | For Gmail or Outlook over SMTP with 2-step verification you need an app password, not your normal password | confirmed | docs/senders.md | Kabir | |
| senders.status_values | connected, disconnected, rate_limited, needs_reauth | confirmed | docs/senders.md | Rohan | |
| senders.linkedin_reauth | LinkedIn sessions expire about every 30 days or when you log in from a new device; fix with Senders > Reconnect | confirmed | docs/senders.md | Kabir | |
| senders.password_change | Changing the mailbox password or revoking access disconnects the sender; reconnect it in Senders | confirmed | docs/senders.md | Kabir | |
| limits.linkedin_invites_daily | Max 25 connection invites per LinkedIn sender per day | confirmed | docs/daily-limits.md | Kabir | |
| limits.linkedin_invites_weekly | LinkedIn itself caps invites at about 100 per week; Larkline marks the sender rate_limited until the week resets | confirmed | docs/daily-limits.md | Kabir | |
| limits.email_daily_max | Max 200 emails per mailbox per day | confirmed | docs/daily-limits.md | Kabir | |
| limits.email_new_mailbox | New mailboxes: we recommend 30 per day for the first 2 weeks | confirmed | docs/deliverability.md | Kabir | |
| limits.daily_limit_scope | A campaign's daily limit is per sender per day, not per campaign total | confirmed | docs/daily-limits.md | Kabir | |
| limits.daily_limit_default | New campaigns start at 50 per sender per day; 0 means the campaign sends nothing | confirmed | docs/daily-limits.md | Kabir | |
| hours.default | Working hours default to Mon to Fri, 09:00 to 17:00 | confirmed | docs/working-hours.md | Kabir | |
| hours.timezone | Working hours use the campaign's own timezone setting, not the lead's and not your browser's | confirmed | docs/working-hours.md | Kabir | |
| hours.lead_timezone | Sending in each lead's own timezone is coming in Q1 2027 | unconfirmed | Kabir, call 2026-10 | Kabir | Left unconfirmed. Only Kabir said Q1 2027, and nothing else mentions the date. Not available today. Workaround: split leads by region into separate campaigns, each with its own timezone. Ask Kabir about the date. |
| hours.overnight | A window cannot cross midnight (end must be after start) | confirmed | docs/working-hours.md | Rohan | |
| campaign.status_values | draft, running, paused, ended | confirmed | docs/campaign-statuses.md | Kabir | |
| campaign.pause_reasons | manual, out_of_credits, sender_unavailable, subscription_inactive, bounce_rate_high | confirmed | docs/campaign-statuses.md | Rohan | |
| campaign.bounce_pause | A campaign auto-pauses when more than 8% of its last 100 emails bounced | confirmed | docs/campaign-statuses.md | Kabir | |
| campaign.edit_running | You can edit steps of a running campaign; changes apply to leads that have not reached that step yet | confirmed | docs/sequences.md | Kabir | |
| sequence.max_steps | 12 steps per sequence | confirmed | docs/sequences.md | Kabir | |
| sequence.delay | Delays are in calendar days, minimum 1; a due step still waits for the next working-hours window | confirmed | docs/sequences.md | Kabir | |
| sequence.stop_on_reply | A lead leaves the sequence when they reply by email or LinkedIn | confirmed | docs/sequences.md | Kabir | |
| csv.max_rows | 10,000 rows per import | confirmed | docs/csv-import.md | Kabir | |
| csv.max_size | 5 MB per file | confirmed | docs/csv-import.md | Kabir | |
| csv.encoding | UTF-8 only; Excel "CSV UTF-8" works, "Unicode Text" (UTF-16) fails | confirmed | docs/csv-import.md | Rohan | |
| csv.required_columns | Needs an email or linkedin_url column; first_name recommended | confirmed | docs/csv-import.md | Kabir | |
| csv.duplicates | Leads already in the workspace (same email) are skipped | confirmed | docs/csv-import.md | Kabir | |
| inbox.sync | Replies from all senders appear in Inbox; mailboxes sync every 5 minutes | confirmed | docs/replies-and-inbox.md | Kabir | |
| integrations.webhook | CRM webhook posts JSON on reply_received, lead_interested, campaign_ended; 3 retries with backoff | confirmed | docs/integrations.md | Rohan | |
| integrations.hubspot | Native HubSpot sync on Growth and Agency | confirmed | docs/integrations.md | Kabir | |
| integrations.salesforce | No native Salesforce integration; use the webhook or Zapier | confirmed | docs/integrations.md | Kabir | |
| integrations.zapier | Zapier works on all plans | confirmed | docs/integrations.md | Kabir | |
| api.access | Public API on Growth and Agency | confirmed | docs/integrations.md | Rohan | |
| api.rate_limit | 60 requests per minute per API key | unconfirmed | Rohan, Slack 2026-09 | Rohan | Left unconfirmed. Only Rohan said 60 requests per minute, and nothing else mentions a limit. Ask Rohan. |
| team.roles | Owner, Admin, Member. Only Owner and Admin see billing | confirmed | docs/team-seats.md | Kabir | |
| team.owner_transfer | Only the current Owner can transfer ownership (Settings > Team) | confirmed | docs/team-seats.md | Kabir | Only the current Owner can transfer ownership. C-0041, C-0045 and C-0241 say Ops can transfer it manually when the Owner has left. This is an edge case, not a contradiction, so the rule stays. |
| deliverability.open_tracking | Open tracking is on by default; we suggest turning it off for first cold emails | confirmed | docs/deliverability.md | Kabir | |
| deliverability.custom_domain | Custom tracking domain via a CNAME to track.larkline.example | confirmed | docs/deliverability.md | Rohan | |
| support.hours | Monday to Friday, 08:00 to 18:00 UTC | confirmed | docs/getting-started.md | Meera | |
| support.first_response | First reply within 1 business day | confirmed | docs/getting-started.md | Meera | |
| support.agency_sla | 4 business hours first response for Agency | unconfirmed | sales deck, 2026-06 | Meera | Left unconfirmed. Only a sales deck says 4 business hours for Agency. The confirmed rule is a first reply within 1 business day, with no separate time for Agency. Ask Meera. |
| data.export | CSV export of leads and activity on every plan | confirmed | docs/account-and-data.md | Kabir | |
| data.retention_after_cancel | Workspace data is kept 90 days after cancellation, then deleted | unconfirmed | Kabir, Slack 2026-07 | Kabir | Left unconfirmed. Only Kabir said 90 days, and nothing else confirms it. High risk: if it is wrong, a customer could lose their data. Safe advice: export leads and activity as CSV before cancelling. Ask Kabir. |
| account.deletion | The Owner asks support; deletion is done within 30 days | confirmed | docs/account-and-data.md | Tara | The Owner must request deletion. C-0059 says Tara can accept a verified written request from the company when the Owner has left. This is an edge case, not a contradiction, so the rule stays. |
| linkedin.inmail | InMail is not supported | confirmed | docs/sequences.md | Kabir | |
| linkedin.salesnav_import | Sales Navigator search import, up to 2,500 leads per search | unconfirmed | Kabir, call 2026-08 | Kabir | Left unconfirmed. Only Kabir said it. Nothing else mentions importing Sales Navigator searches or a 2,500-lead limit. Ask Kabir. |
| agency.white_label | White-label client portal on Agency | unconfirmed | sales deck, 2026-06 | Kabir | Left unconfirmed. Only a sales deck mentions it. Nothing in the documents or conversations does. Ask Kabir. |
| referral.discount | Referred customers get 20% off their first 3 months | unconfirmed | Meera, Slack 2026-06 | Tara | Left unconfirmed. Only Meera said 20% off for 3 months. Tara, who decides discounts, said she can't confirm it. Ask Tara. |
 
