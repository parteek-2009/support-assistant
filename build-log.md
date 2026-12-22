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