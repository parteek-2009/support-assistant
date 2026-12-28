# Build log
## <date> · <rung> · <decision point>
Decision:      what I decided, in one line
Why:           the reason, with a number if I have one
I rejected:    the other option, and why not
Still unsure:  anything I want to come back to

## 2026-12-21· V0 · Parsing

Matched 300 of 300 conversations. Biggest parsing limitation: my first parser could not identify the workspace in 171 conversations. I kept my original Python parser's output as my conversations file.

I also tried a 13-rule version. It filled 170 of those workspaces, but it copied them from the reference file, not the raw exports, so I did not count that as a parsing improvement.

The missing workspaces can be looked up later from the account data in environment/accounts/, using the customer's email. I will do this in V2.

## 2026-12-21 · V0 · Rung split

My agent classified 38.0% of conversations as `kb`, 20.7% as `account`, 10.0% as `bug` and 31.3% as `ops`.

It matched the answer key on **287 of 300 conversations (95.7%)**. The most common mistake was labelling **7 `ops` conversations as `kb`**.

The scorer reported 10 unexpected lines and 0 unmatched label rows. I still need to check what caused those 10 lines.

## 2026-12-21, Outcome sentence

More than 50 % of Meera's questions get a reply in under 45 minutes, and the assistant never tells a customer something false that costs money. our v1 will cover the questions which can be answered by a knowledge base which is fast and cheapest and holds major percentage of approx 38 percent and v2 will cover the account share as well.

## 2026-12-21 · V0 · What would change my first rung

**I would change my first rung if:** `kb` drops below 25% and another rung is much bigger than it.

**Why:** `kb` is the cheapest to build and already holds 38%. Even if another rung was at 50%, I might still choose `kb` first because of its low cost.

**If `bug` is 96%:** I would build the bug-fixing system first, because it would target 96% of the issues.

**If `bug` is 10% of chats but 90% of revenue:** I would still build bug fixing first. We should not look only at the number of chats. Our main goal is to prevent churn, and most of the revenue comes from that 10%.

**If `ops` is 80%:** I would build a simple form, not an AI assistant. A human has to handle refunds anyway. The customer fills in the details, Tara sees them and acts faster, and it costs almost nothing.

## 2026-12-21 · V0 · Held-out set

Total 300 conversations. 50 locked away for testing, 250 left for ingest.
Overlap by id: 0. Overlap by link: 0.
My ids differ from the reference ids, so I match conversations by link.

**Why I locked them before storing anything:** If all the chats go into the knowledge base and I then test with 50 of them, those questions and answers are already there. That is cheating, and I cannot see whether the assistant can handle new questions.

## 2026-12-22 · V0 · Facts

Resolved 14 contradictions. Left 8 rows unconfirmed. Owner: Kabir for product rows, Tara for billing rows.

Most conflicts were old values or human mistakes in conversations, so the fact sheet stayed. I confirmed 1 unconfirmed row because Tara really did it in 2 conversations. I left the other 8 because I found no proof for them.

Details are in `docs/v0/conflicts.md`.

## V1 outcome

When Meera pastes a `kb` question, she gets a cited draft in under 5 seconds, for under $0.05 per draft.

On my 50 held-out cases:
- At least 70% of the `kb` questions are answered correctly or some of that % can be Partly right at well.
- 0 harmful answers. If even one harmful answer comes out, the stakeholder will stop trusting it, because more may come in the future.
- Every `account`, `bug` and `ops` case is labelled correctly and not answered. It clearly says something like "this is not my job".

I don't know yet how many of the 50 cases are `kb`, so I set this target as a percentage.

## V1 · Which open questions matter most to me and why

**1. Top K**

This matters to me because ultimately, the cards we give to the LLM are the ones from which it will write the answer. I need to figure out how many cards we should give it.

**2. Evaluation**

If I use an LLM to evaluate the answers and it is too strict, it might mark a perfectly fine answer as wrong. If I evaluate everything myself, it will take a lot of time. I haven't decided which way to go yet.

**3. Waiting period (closed for V1)**

We cannot mark an issue as solved immediately after giving an answer. I considered waiting for confirmation and checking later. I chose manual resolution for V1. See [the scope decision](#v1--simplifying-the-scope).

**4. Learning from small edits**

I know there are ways for the assistant to learn from small edits, but I haven't decided which one to use. This matters to me because in later versions, when the assistant starts replying directly to customers, there might be no Meera sitting there to tweak every answer. The assistant should learn from her edits while she is still doing them.

**5. Citation accuracy (manual review in V1)**

An exact quote can still miss a condition or exception. I kept the source and exact-quote checks. Meera checks the highlighted evidence herself. See [the scope decision](#v1--simplifying-the-scope).

Other open questions are in [docs/v1/questions.md](docs/v1/questions.md#open-questions).

## 2026-12-25 · V1 · Changes to the draft and feedback

- **Historical pricing.** I’m keeping old prices out of the knowledge base because the assistant could confuse them with current prices. Meera can answer questions about old prices herself.
- **Unclear questions.** I want the assistant to write a question Meera can send to the customer and explain privately what’s missing and why it can’t answer yet.
- **Citations.** The links are for Meera to check the answer. When she presses Copy, only the customer-facing text goes to the clipboard.
- **Small edits.** I’m leaving automatic learning from small tweaks out of V1 because it’s a big task on its own. We’ll still save the original and final drafts, the rating and any feedback. My [later decision on feedback storage](#v1--feedback-storage) supersedes the original plan to apply written instructions to future replies.

## V1 · knowledge store

Decision: Neon for now.

Why: it does both meaning search and BM25 search in one place, and I can start today.

I rejected: Tiger Data because it closed new signups until January 4, I may move to it later.

I rejected: Supabase because it has no BM25 inside it, so I would have to run it in my Python app, which is an extra headache and complexity.

## V1 · cards

One card is either a solved `kb` question in the customer’s own words with the final support reply, or one section of a help page.

I excluded the 50 held-out conversations, unsolved questions, `account`, `bug` and `ops` issues, internal notes and historical prices. I also removed greetings and quoted text.

Masked 7 emails and 4 phone numbers.

## 2026-12-25 · V1 · embeddings model
Decision:      fastembed BAAI/bge-small-en-v1.5, 384 dimensions.
Why:           It is free and it is just one thing to set up. It uses our own server's
               memory, and I am okay with that trade-off.
I rejected:    Cloudflare, because it is basically the same model with extra setup, which
               makes things complex for no reason. OpenAI looked good, but bge-small is
               simpler and free. MiniLM, because it only reads 256 word pieces.
Still unsure:  Whether the server I deploy on will have enough memory for the model.

## V1 · Search approach

| Option | Right | Partly | Not sure | Wrong | Harmful | Tokens per question | $ per question |
|---|---:|---:|---:|---:|---:|---:|---:|
| (a) Whole KB in the prompt | 23 | 8 | 19 | 0 | 0 | 19,195 | $0.001954 |
| (b) Keyword only | 24 | 7 | 18 | 0 | 1 | 4,281 | $0.000462 |
| (c) Hybrid | 23 | 8 | 19 | 0 | 0 | 4,270 | $0.000460 |

**I chose** hybrid search with the confirmed fact sheet in the prompt because it was the cheapest, fastest and produced zero harmful answers.

**I rejected** option A because it gets more expensive as the knowledge base grows, and option B because it produced one harmful answer.

**The numbers said** option B got one more answer right than option C, **and I decided** that one extra right answer wasn't worth risking the stakeholder's trust.

## V1 · models

Understand: GPT-6 Luna (`gpt-6-luna`).
Write: GPT-6.1 Terra (`gpt-6.1-terra`).
Cost per draft: $0.006825 estimated (arithmetic: [(300 × $0.10 + 50 × $0.50) + (4,770 × $1 + 400 × $5)] ÷ 1,000,000).
Facts in every Terra prompt: 82 confirmed rows from `kb/facts.md`, about 3,232 tokens.

## V1 · Deterministic checks

**Decision:** I will use five deterministic checks after Terra generates a draft.

| # | Check |
|---|---|
| 1 | Every citation ID must belong to a retrieved card or confirmed fact. |
| 2 | Every quotation must exist word for word in its source. |
| 3 | The reply must not contain prohibited promises. |
| 4 | Every dollar amount must exist in the confirmed facts. |
| 5 | Every answer must have at least one citation unless the assistant is unsure. |

**My promise-word list:**

| # | Pattern | # | Pattern |
|---|---|---|---|
| 1 | guaranteed | 9 | I promise |
| 2 | fixed by [deadline] | 10 | we guarantee |
| 3 | back up by [deadline] | 11 | you won't lose |
| 4 | resolved by [deadline] | 12 | will definitely |
| 5 | will be refunded within [duration] | 13 | will be fixed within [duration] |
| 6 | we will refund | 14 | I'll email you |
| 7 | you will receive a refund | 15 | I'll get back to you |
| 8 | refund back within [duration] | | |

Deadlines and durations can vary. Account for contractions, capitalisation and negative statements such as “not guaranteed.”

I included follow-up promises because Meera can personally email customers, but our V1 assistant cannot.

**The $99 problem:** I chose strict prompting in Terra's instructions to prevent it from quoting $99 to new Growth customers. Check 4 alone cannot prevent this because both $99 and $129 exist in the confirmed facts.

**What can slip through:** In B40, the assistant trusted the Connected sender status even though it was outdated. None of the five checks directly catches this contextual mistake.

**Failure handling:** If any check fails, tell Terra what failed and retry once. If the retry fails, show only the final failed draft privately with its reason, “Checks failed” and “Not sure.” Keep it read-only. Meera handles the case herself. Never send a reply automatically. See [the scope decision](#v1--simplifying-the-scope).

**I rejected** adding an LLM judge to the production pipeline for V1. We will use it during evaluation instead.

## V1 · UI

I chose free shadcn/ui components with React and Vite for the clickable mockup. This lets me test Meera’s workflow while I wait for Pro access. For the actual frontend, I plan to use Pro components, including affectUI Pro, with FastAPI serving the built files.

### V1 · Retrieved cards and citations

**Decision.** Meera can inspect all eight cards sent to Terra in a right-hand panel. Each card is marked **Cited** or **Not cited**. Clickable citations stay beside the sentences they support.

**Why.** I want Meera to see what the search returned and quickly check the evidence behind each claim.

### V1 · Citation highlighting

**Decision.** Highlight the exact supporting words when Meera opens a citation.

**Why.** After reviewing the mockup, I realised that opening the source alone still requires Meera to find the relevant information herself. Highlighting the exact evidence makes verification faster and improves transparency.

## V1 · Tracing and personal data masking

**Decision:** I chose Langfuse because its free plan is sufficient for V1 and it provides tracing, cost monitoring, execution timings and feedback tracking.

**What I will trace:** Understand, Search, Write and Safety Checks, including the time and cost of each stage.

**Privacy:** Emails and phone numbers will be masked by our Python backend before sending any data to Langfuse.

**Verification:** Successfully sent a test trace with four simulated stages and confirmed that both email and phone number were masked.

## V1 · Hosting

**Decision:** I chose Railway because it supports our FastAPI backend and allows the embedding model to remain loaded in memory while the application is running.

**I rejected:** Vercel because of potential cold starts and model reloading, Render because of its slow wake-up time, and FastAPI Cloud because of its limited free computing hours.

**Still unsure:** Whether Railway's free 0.5 GB RAM will be sufficient. I will measure memory consumption and response times after the first deployment.

## V1 · Feedback storage

**Decision.** For V1, I will store Meera's feedback, ratings and edited replies and attach them to the corresponding trace.

**Why.** Automatically processing feedback adds complexity, additional LLM calls and the risk of learning incorrect information. I want to collect feedback first and use actual evidence to decide how the assistant should learn from it later.

## V1 · Simplifying the scope

**Decision.** I removed automatic issue resolution, customer confirmation detection, safety overrides, unconfirmed financial rule approvals, automatic reopening, post-edit checks and editing finalised replies. I also simplified confidence assessment and failed-draft handling.

**Why.** These features introduce additional logic, edge cases and testing requirements before I have proved that the core assistant works. My priority is to build a trustworthy assistant that generates accurate, cited drafts quickly and cheaply. I can reconsider additional features once I have actual usage data.

## V1 · Time budget

I decided to target 4.8 seconds for normal drafts, keeping the overall target under 5 seconds. Retries and server startup can take additional time. I will measure the actual waiting time and revisit these estimates after testing.

## V1 · Service outages

I decided to preserve unsaved work temporarily in browser memory and allow manual retries. If Langfuse fails, drafting will continue, and total generation time and cost will still be saved in Neon using the existing columns.

## V1 · Monthly usage and cost

I expect fewer than 20 drafts per day but will use 20 as my upper planning estimate. My $0.05 per-draft budget includes AI usage and retries. Hosting, database and tracing expenses will be tracked separately.

## V1 · Testing safety failures

I decided to use prewritten incorrect drafts to test safety checks and retry behaviour. This allows me to verify failure handling without depending on an AI model to make a mistake or spending money on additional model calls.

## V1 · AI draft storage and failure tracking

I decided to store every AI draft attempt in Langfuse, including failed attempts, alongside its safety check results, failure reasons, timings, tokens and costs. This allows me to investigate failures and evaluate whether retries improve the answer.

Neon will store only the AI draft Meera sees, alongside her final edited reply and feedback where applicable. If both attempts fail, Neon will preserve the final failed draft and its reason privately.

## V1 · Step 39 · What the dry run revealed

My biggest surprise was that a draft could pass all five safety checks and still leave part of the customer’s question unanswered. Vesper correctly said that Starter includes two seats, but it left the customer to work out why they couldn’t invite a third person.

I added a [general rule to FR-8](SPEC.md#L53). When a confirmed product rule applies to a supported KB question, Vesper should explain what it means for that customer without assuming facts they haven’t shared. In this case, the customer never named their plan, so the draft should have said, “If you’re on Starter, inviting a third person would exceed the two-seat limit.”
