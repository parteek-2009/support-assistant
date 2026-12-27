# Support Assistant V1

## Outcome in one sentence

When Meera pastes a `kb` question, she gets a cited draft in under 5 seconds, for under $0.05 per draft.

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

**Any one of these is enough to count an issue as solved.**

- The customer explicitly confirms the fix worked.
- Someone confirms the requested action was completed.
- An informational question receives a complete answer with clear evidence of resolution.

### When to mark an issue as solved

Sending a reply doesn’t automatically mark the issue as solved. Wait for confirmation.

- **Customer confirmation.** Meera pastes the customer’s message confirming that the fix worked into the same conversation.
- **Meera’s confirmation.** Meera presses **It is solved** to confirm the issue is resolved.
- **Automatic resolution.** If neither confirmation arrives before the waiting period ends, the assistant marks an informational question as solved only if the answer was complete and there’s clear evidence of resolution.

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

Confidence tells Meera how sure the assistant is that the answer is correct and can solve the problem. Show **High**, **Medium** or **Low** in a small, separate box outside the draft. If any check still fails after the retry, show **Not sure** for both attempts. Explain why in the private note. A percentage would imply a calibrated probability we don’t have.

| What the assistant finds | What Meera sees |
| --- | --- |
| The confirmed fact sheet gives the exact answer and there are no matching past conversations. | **High** |
| Highly relevant cards agree with each other and the confirmed facts. | **High** |
| Five relevant conversations agree on a non-financial answer the fact sheet doesn’t cover. | **High**. Explain that the support comes from past conversations and show the citations used. |
| Four cards agree with the confirmed fact and one contradicts it. | **Medium**. Point out the contradiction. |
| Relevant sources disagree substantially. A 60/40 or 70/30 split between answers is a rough example of that disagreement. | **Low**. Explain the different answers. |
| Two equally relevant answers directly contradict each other and neither can be verified. | **No customer draft**. Show both answers privately and explain why the assistant can’t choose one. |

### When a financial rule is unconfirmed

Even if five past replies agree on a refund rule, **don’t draft an answer to that question until Meera confirms the rule**.

1. Show Meera the five conversations privately and explain that the fact sheet doesn’t confirm the rule so does she wanted to draft a reply from it?

2. Once she confirms, write the draft with **High** confidence. Ask whether this is a one-time exception or a permanent addition to the knowledge base.

## Checks before Meera sees it

Check citations, whether the assistant actually retrieved the cited sources, unauthorised promises or guarantees, financial claims, abusive or harmful language and customer privacy. There’s no separate scope check. Each question already has a label.

1. If a check fails, send the draft and the failed checks back to the assistant for correction. **Retry once. Two attempts in total.**
2. If the second attempt passes, show Meera which check failed and what the assistant corrected.
3. If any check still fails after the retry, show both drafts to Meera in the private chat, including drafts without citations. Mark both **Checks failed** with confidence **Not sure**. Explain what failed on each attempt and why. Never send either draft automatically.

Meera can edit either of the drafts shown in private chat. She can also approve one unchanged even if a check still fails. Every override requires a reason, even if Meera makes a small edit or gives a thumbs up. Record the failed check, Meera’s approval and her reason.

## Trust and feedback

“It should not feel like a black box.” Meera should be able to check the draft in 10 seconds and click through to the exact information behind it.

Save the original draft, Meera’s final text, her thumbs up or down and any feedback she provides. If she gives a reason, compare it with what changed. Keep small edits in the saved reply. In V1, an edit on its own doesn’t change how the assistant writes future replies. If her feedback is confusing, ask her to clarify. If it contradicts an instruction, show her the conflict and let her decide.

| What Meera says | What happens |
| --- | --- |
| Clear behavioural feedback that doesn’t conflict, such as “Keep your replies shorter.” | Apply it immediately across all future conversations. |
| A new fact the knowledge base doesn’t contain. | Tell her it’s new. Ask whether it’s a one-time exception or should be added permanently to use it later on similar questions. Add it to the knowledge base only if she approves the permanent addition. |
| Something that contradicts a confirmed fact. | Show both versions with citations. Ask what she wants to change like change her decision or If she wants to replace the fact, confirm twice, including asking if she checked with the owner. |

Kabir owns product facts and Tara owns billing facts. Meera has final authority. If she says she hasn’t checked with Tara and still asks to replace a billing fact, make the change. The assistant asks about owner approval and takes Meera’s word for it.

When Meera approves adding a new fact or changing an existing one, record her exact message, her approval and the time.

## What V1 will not do

- It won’t sit in Slack or send replies. Meera edits and sends.
- It won’t look inside a customer’s account or logs.
- It won’t fix bugs, make staff decisions or authorise refunds.
- It won’t add new help pages automatically when Kabir writes them. Someone has to validate them first.

## Speed, cost and what we watch

The [build log](../../build-log.md) gives the wider outcome. “More than 50 % of Meera's questions get a reply in under 45 minutes, and the assistant never tells a customer something false that costs money.”

In V0, 114 of 300 conversations (38.0%) were `kb`. That’s the share of past conversations we chose to start with.

For each draft, trace how long it took, what it cost, the source links, which checks failed and what happened on the retry. Retrieving, checking the output and trying again take time. Keep customer details out of traces.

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

- **Sidebar** — Start a **New Conversation** or return to a customer’s conversation. The customer’s name can be the conversation title. similarly chatgpt's or claude's side pannel so something like that.
- **Customer draft** — Meera edits the reply in place. She must give a thumbs up or down before pressing **Done**. **Done** saves it as final in that conversation and reveals **Copy**. Copy puts only the customer-facing text on the clipboard. Meera’s clickable citations and their links stay out of the copied reply. To change a final reply, press **Edit**, make the change and press **Done** again.
- **Citations inside the draft** — Place each clickable citation directly beside the sentence it supports. If two sources support the same sentence, show both citations there.
- **Retrieved cards** — Show all 8 cards sent to Terra in a panel on the right. Mark a card **Cited** if the draft links to it and **Not cited** otherwise. These labels tell Meera which cards the draft cites. They don’t tell her which cards influenced Terra’s wording.
- **Alongside the draft** — Show the label. Display **High**, **Medium** or **Low** in a small, separate confidence box outside the draft. If a check still fails after the retry, show **Checks failed** and set confidence to **Not sure**.
- **Cost and time** — After every draft, show Meera the exact cost and the exact time it took to generate that draft.
- **Private chat** — Show the reasons for confidence, unanswered questions, conflicts, failed checks and requests for confirmation. Meera can leave feedback with her rating. A **thumbs down** always requires a written explanation. With a **thumbs up**, she can leave the draft unchanged or make small edits without explaining them, unless she overrides a safety check.

## Open questions

1. **Evaluation.** Who judges whether the draft would solve the customer’s problem? The choice between human review and an LLM is open. Under the current [repository rules](../../AGENTS.md), only the human can open the answer key.
2. **Waiting period.** How long should the assistant wait after Meera sends a reply before checking whether it can mark the issue as solved automatically?
3. **Citation accuracy.** How will the assistant verify that a cited source actually supports the exact claim it makes, including all relevant conditions and exceptions, even when the citation is valid and confidence is High?
4. **Ingest.** How do we bring the help docs, confirmed facts and eligible conversations into the knowledge base?
5. **Storage and search.** Where do we store the knowledge base and run keyword and semantic searches?
6. **Personal data.** How do we handle personal data in conversations, cards, feedback and traces?
7. **Guardrails.** What guardrails do we need in V1, and how will we enforce each one?
8. **Cleaning.** When we clean a conversation, what exactly do we remove and what do we keep in the original words?
9. **Card format.** What does one complete card look like, and which fields does it contain?
