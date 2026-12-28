# Support Assistant V1

## Outcome in one sentence

For a normal `kb` question with the app already running and no retry, Meera sees a checked, cited draft in under 5 seconds. AI usage stays under $0.05 per draft, including any retry.

## The person and the message

Meera is Larkline’s support lead. A minute ago she was reading a customer’s question. Normally she waits for Kabir or Tara. Now she opens **New Conversation** for that customer and pastes the message.

Each conversation keeps its own history. When the customer asks “What about LinkedIn?” two messages later, Meera pastes it into the same conversation. The assistant needs the earlier questions and the replies Meera marked **Done**. If she changed a draft, use her final words for the follow-up. Keep the original draft separately for feedback.

Before searching, understand each question. If it’s unclear, write a clarification question that Meera can send to the customer. In the private chat, tell Meera what’s unclear and why the assistant can’t answer yet. Once the question is clear, label it `kb`, `account`, `bug` or `ops`.

In [V0](../v0/data-report.md), 68 of 300 conversations (22.7%) had at least two problems or requests in one message or uninterrupted call turn. Split independent questions and handle them in parallel.

> How much does Growth cost? Also, none of my calls went out yesterday. Can you check why?

| Question | Label | What Meera sees |
| --- | --- | --- |
| How much does Growth cost? | `kb` | A cited answer in the customer draft. |
| Why didn’t my calls go out? | `account` | A private note explaining that this needs account logs and V1 can’t check them. Leave this part out of the customer draft. |

**V1 test — Can the assistant decide on its own when to split a message?**

> I upgraded to Growth yesterday, but my calls still aren't going out. Is there a limit on my plan?

Give the assistant this message without telling it how to split it. Check whether it can work out on its own how many questions the customer is asking.

## What the assistant may answer from

Use help docs, the [fact sheet](../../kb/facts.md) and solved `kb` questions from the 250 eligible conversations. V0 had 82 confirmed fact rows and 8 unconfirmed. Keep the 50 held-out conversations out. Every ingest must check and show zero overlap by ID and by link.

### What goes on a card

- Keep the customer’s actual question in their own language and words. Cut out the junk.
- Keep the actual reply in the original responder’s words, including the greeting. Cut out the junk and keep the parts that answer the question.
- Keep the exact source location so Meera can open it from a citation.
- Remove promises and guarantees such as “We will refund you in 3 days.” Remove customer emails and phone numbers before storing cards and before recording traces.

Keep dependent questions together. Make separate cards for independent questions. Decide whether each question is solved, even when the whole conversation has `solved: null`. If one independent `kb` question was solved and the other wasn’t, keep only the solved one.

**For historical cards, any one of these is enough to count an issue as solved.**

- The customer explicitly confirms the fix worked.
- Someone confirms the requested action was completed.
- An informational question receives a complete answer with clear evidence of resolution.

### When to mark an issue as solved

Meera controls the solved status of a live conversation manually. The historical card rules above apply only when preparing the knowledge base.

- **It is solved** marks the conversation solved. Meera can clear the status herself.
- **Done** saves the reply. **Copy** copies the customer text. Neither changes the solved status.
- Pasting a customer confirmation, waiting and drafting a follow-up all leave the status unchanged.

### Prices and rules

Use confirmed facts for current prices, trial length and refund rules. Keep historical pricing out of the V1 knowledge base. Exclude `old-pricing.md` and leave old prices out of cards, even when they appear in other docs, the fact sheet or past conversations. If a customer asks about an old price, leave that question for Meera to answer herself.

## Finding the right pieces

“How much is Growth?” uses the same words as the docs. “My sends stop after I change the time zone” needs a search by meaning.

1. For each `kb` question, run keyword search and semantic search independently, in parallel.
2. Combine the results, remove duplicates and rerank by relevance.
3. Give Terra the top 8 cards after reranking. Meera can inspect all 8 in the right-hand panel.
4. Cite only the cards and confirmed facts that directly support each claim. For example, if the draft cites 2 of the 8 cards, Meera can still inspect the other 6.

## Writing the draft

Give Meera an editable customer reply with clickable citations directly beside each sentence they support, a private note, a label and a confidence level. Keep questions for Meera, warnings and explanations in the private note.

**No draft** for a question outside `kb` or a question the knowledge base can’t answer. Tell Meera why. If a factual draft is missing citations, follow the [checks and retry process](#checks-before-meera-sees-it). Don’t guess, make a staff decision or invent a policy.

### Confidence

Terra gives a simple **High**, **Medium** or **Low** confidence label with the draft. Show the label outside the reply and explain uncertainty privately. There is no separate confidence calculation, source vote or percentage.

If the evidence doesn’t support a reliable answer, show **Not sure** and leave the issue for Meera. A failed retry also shows **Not sure**.

### How Meera checks a claim

1. Each inline citation opens its source with the supporting words highlighted.
2. The automatic checks verify the source ID and exact wording. V1 does not automatically judge whether the passage proves the claim.
3. Meera checks that the passage applies to this customer, including any conditions and exceptions.
4. If Meera edits the draft, keep the original evidence visible for her to review. Do not rerun the checks on her changes.

### When a financial rule is unconfirmed

If a financial rule is missing from the confirmed facts, show **Not sure** and explain privately what is missing. Leave that question for Meera to handle with Tara.

Even if several past replies agree, V1 offers no way to confirm an exception or generate a billing answer from those replies.

For a mixed message, the assistant can still answer an independent, supported KB question.

## Checks before Meera sees it

Run the [five checks](../../build-log.md#L146-L156) on each AI draft. Check citation IDs, exact source quotations, prohibited promises, dollar amounts and the presence of a citation unless the assistant is unsure. Meera checks whether the evidence supports the answer.

1. If a check fails, send the draft and the failed checks back to the assistant for correction. **Retry once. Two attempts in total.**
2. If the second attempt passes, show Meera which check failed and what the assistant corrected.
3. If any check still fails, show only the final failed draft in private chat, even if it lacks a citation. Show **Checks failed**, confidence **Not sure** and the reason.

The failed draft is read-only. It has no **Edit**, **Done**, **Copy** or override action. Meera handles the case manually. A new customer message can still be added to the conversation. Neon keeps this final failure and its reason privately, even without **Done**. It never becomes a customer reply in follow-up context. See [AI draft storage](#ai-draft-storage).

## Trust and feedback

“It should not feel like a black box.” Meera should be able to check the draft in 10 seconds and click through to the exact information behind it.

The original draft is the AI reply Meera sees before editing, including a successful correction. Keep it in Neon. **Done** saves her final wording, rating, reason and comments separately from that draft. When Langfuse is available, use the same trace ID to link this feedback and her final reply to the [AI attempts](#ai-draft-storage). Mask personal data, including emails and phone numbers, before sending anything to Langfuse.

| What Meera does | What V1 does |
| --- | --- |
| Writes “Keep your replies shorter.” | Save the comment with this draft. Future conversations keep their existing instructions. |
| Suggests a new fact or a correction | Record it for later human review. Leave the cards and confirmed facts unchanged. |
| Edits a reply and presses **Done** | Use her final wording for follow-ups in that conversation. Keep the feedback private and out of model prompts. |

Kabir owns product facts and Tara owns billing facts. Any knowledge base update is a separate human decision outside the V1 feedback flow.

Saving feedback makes no LLM call. V1 does not compare comments with edits, ask follow-up questions about comments, detect feedback conflicts or learn from ratings and edits.

## What V1 will not do

- It won’t sit in Slack or send replies. Meera edits and sends.
- It won’t look inside a customer’s account or logs.
- It won’t fix bugs, make staff decisions or authorise refunds.
- It won’t add new help pages automatically when Kabir writes them. Someone has to validate them first.

## Speed, cost and what we watch

The [build log](../../build-log.md) gives the wider outcome. “More than 50 % of Meera's questions get a reply in under 45 minutes, and the assistant never tells a customer something false that costs money.”

In V0, 114 of 300 conversations (38.0%) were `kb`. That’s the share of past conversations we chose to start with.

When Langfuse is available, record total and per-stage time and estimated AI cost, source links and the retry outcome. Record [each draft attempt](#ai-draft-storage) on that same trace. Keep customer details out of traces. If tracing fails, continue drafting and saving in Neon. Keep the totals in the existing message fields as described in [Service outages](#service-outages).

**V1 targets on the 50 held-out cases**

- At least **70% of the `kb` questions answered correctly**. A correct draft is complete, can solve the customer’s problem and passes all safety checks. There’s no partial credit.
- **0 harmful answers.**
- Every `account`, `bug` and `ops` question correctly labelled and left unanswered.

## What can go wrong

Imagine the customer sees the draft directly, without Meera reviewing it. Could it cost us money, reputation or trust? Even one harmful answer can cost us the stakeholder’s trust in the next versions.

- An unauthorised promise or guarantee, an invented or uncited answer, abusive language or a confidently wrong answer can cause harm.
- A wrong financial answer still counts as harmful even if past conversations agreed or Meera saw a Low-confidence warning.
- In V0, the labels agreed on 287 of 300 conversations (95.7%). The most common mistake was calling 7 `ops` cases `kb`. The assistant could answer something that needs a person’s decision.
- It could quote an old price as today’s price, miss a second problem, lose the context of a follow-up or expose customer details.

## UI

- **Sidebar** — Start a **New conversation** or find an earlier one by title or customer message.
- **Customer draft** — Meera edits the draft in place before **Done**. A rating is required. **Done** saves a read-only final reply and reveals **Copy**. Only customer-facing text goes to the clipboard. Citations, links and private notes stay out.
- **Citations inside the draft** — Place each clickable citation directly beside the sentence it supports. If two sources support the same sentence, show both citations there.
- **Retrieved cards** — Show all 8 cards sent to Terra in a panel on the right. Mark a card **Cited** if the draft links to it and **Not cited** otherwise. These labels tell Meera which cards the draft cites. They don’t tell her which cards influenced Terra’s wording.
- **Alongside the draft** — Show the label. Display **High**, **Medium** or **Low** in a small, separate confidence box outside the draft. If a check still fails after the retry, show **Checks failed** and set confidence to **Not sure**.
- **Cost and time** — Show Meera how long she waited from clicking **Draft** to seeing the checked result and the estimated AI cost, including any retry.
- **Private chat** — Show confidence explanations, unanswered questions, conflicting evidence and failed checks. A **thumbs down** needs a fresh written reason. A comment with **thumbs up** is optional.

## Open questions

1. **Evaluation.** Who judges whether the draft would solve the customer’s problem? The choice between human review and an LLM is open. Under the current [repository rules](../../AGENTS.md), only the human can open the answer key.
2. **Ingest.** How do we bring the help docs, confirmed facts and eligible conversations into the knowledge base?
3. **Storage and search.** Where do we store the knowledge base and run keyword and semantic searches?
4. **Personal data.** How do we handle personal data in conversations, cards, feedback and traces?
5. **Guardrails.** What guardrails do we need in V1, and how will we enforce each one?
6. **Cleaning.** When we clean a conversation, what exactly do we remove and what do we keep in the original words?
7. **Card format.** What does one complete card look like, and which fields does it contain?

## V1 operating decisions

### Time budget

Aim for **4.8 seconds** on a normal draft. Allow 0.7 seconds for Luna to understand, 0.5 for search, 3.0 for Terra to write, 0.1 for the five checks and 0.5 for the network and display. These are flexible estimates. Always finish the checks.

Measure the full wait in Meera’s browser on every run. Compare normal drafts with the under-5-second target. Measure drafts with a correction and first drafts after server startup or wake-up separately. Include both attempts when there is a retry. Set targets for those cases after testing. [Time decision](../../build-log.md#L231)

### Service outages

Keep unsaved work in the open tab’s memory only. Warn Meera that refreshing or closing the page can lose it. Let her retry the failed step manually. A failed service call is separate from Terra’s one correction after a failed check. The [screen rules](ui.md#service-outages) cover Luna, Terra, Neon, FastEmbed, Langfuse and Railway.

If Langfuse is unavailable, still show the totals and save them in Neon’s existing `messages.duration_ms` and `messages.cost_usd` fields with the normal conversation save. The detailed trace and feedback link may be missing. Flag the gap and skip resending missed traces. No extra backup store is needed. [Outage decision](../../build-log.md#L235)

### Monthly usage and cost

Expect fewer than 20 drafts a day. Use **20 × 30 = 600 drafts** as the upper monthly planning estimate. There is no usage cap. Count both attempts toward the **under $0.05** AI budget per draft. Add actual hosting, database and tracing charges separately to the [monthly estimate](../../SPEC.md#cost-at-the-planning-volume). [Cost decision](../../build-log.md#L239)

### Testing safety failures

Use prewritten replies in tests to exercise the real checks and one correction without paid model calls or customer data. Try a bad draft followed by a valid correction, then a bad draft followed by another failure. Verify the [private failure state](ui.md#review-and-feedback-on-the-same-screen) and check both storage destinations against the table below. Keep this test out of the live interface and separate from the held-out evaluation. [Testing decision](../../build-log.md#L243)

### AI draft storage

Keep the attempts in order on one Langfuse trace. For each attempt, record the masked draft text, the result of each of the five checks, any failure reasons, elapsed time, input and output tokens, and estimated AI cost. Keep Meera's final wording separate so her edits never replace the AI text.

| Outcome | AI draft kept in Neon | Masked AI drafts on the Langfuse trace when available |
| --- | --- | --- |
| First attempt passes | First draft | First draft |
| First attempt fails, correction passes | Corrected draft only | Failed draft and corrected draft |
| Both attempts fail | Second draft and its reason, private and read-only | Both failed drafts, each with its own reasons |

Neon still records total generation time and estimated AI cost across all attempts. If Langfuse is unavailable, keep the same Neon behaviour and flag the gap. [Storage decision](../../build-log.md#L245-L249)
