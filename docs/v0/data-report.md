# Support conversations by rung

Each of the 300 conversations in [conversations.jsonl](conversations.jsonl) has one label and a one-line reason in [rungs.jsonl](rungs.jsonl). The 20 approved examples retain their labels.

## V0 results

| File | What it shows | My number |
|---|---|---|
| `docs/v0/conversations.jsonl` | My parse of the raw exports | 300 conversations |
| `docs/v0/data-report.md` | The rung split | kb 38.0% / account 20.7% / bug 10.0% / ops 31.3% |
| My score from Step 11 | How good my agent's labels were | 95.7% agreement (287 of 300) |
| `docs/v0/heldout-ids.txt` and `ingest-set.jsonl` | The exam, locked away | 50 + 250 |
| `kb/facts.md` | The facts a human confirmed | 82 confirmed rows |


| Rung | What resolution required | Count | Percent |
| --- | --- | ---: | ---: |
| `kb` | Past cases or documentation | 114 | 38.0% |
| `account` | Inspection of a customer account or logs | 62 | 20.7% |
| `bug` | A code fix | 30 | 10.0% |
| `ops` | A staff decision or action | 94 | 31.3% |
| **Total** | | **300** | **100.0%** |

The label reflects what it took to resolve the most demanding issue in the full conversation. For example, C-0003 needed a refund decision even though CSV instructions answered the other question. In C-0115 the customer added seats independently with instructions, so it counts as `kb`.

## Message review

**68 conversations (22.7%)** contained at least two distinct problems or requests in one customer message or uninterrupted call turn. Each conversation counts once. I counted requests that could be answered or acted on separately, such as a plan upgrade and a switch to annual billing. I excluded repeated symptoms, details of the same question, and issues introduced in later turns. For example, C-0112 raised the mailbox issue after the trial extension.

**1 conversation (0.3%)** remained too vague to label confidently after all replies. In C-0292, “the november one” did not identify a workspace or campaign. Its provisional label is `account` because the next step after clarification is a log check. It remains in the table. An unresolved issue counted as clear when the required action was identifiable.

## Example questions

These are verbatim excerpts from customer messages.

### `kb`

- **C-0005** — “Is it possible that these credits go to next month?”
- **C-0140** — “If a lead reply to my first email, he still get second email?”
- **C-0146** — “Hi, we have about 25,000 leads to upload and it keeps failing. Is there a limit?”

### `account`

- **C-0092** — “hi. credits gone. used 640 today?? its not working. please explain”
- **C-0211** — “But on the Senders page my LinkedIn sender says Connected with a green dot. So what is it?”
- **C-0243** — “uploaded my lead list twice yesterday, campaign Q4 Logistics still shows 0 leads. no error shown, nothing. whats going on”

### `bug`

- **C-0015** — “Hello, i try import csv and it say email column missing. but column is there, first one named email. i save from excel as CSV UTF-8 like in docs. what is wrong?”
- **C-0129** — “Dashboard show reply rate 140 percent for our campaign Indigo Q3. This is not possible, no?”
- **C-0229** — “my credits dropped twice for one email?”

### `ops`

- **C-0009** — “Is it possible to get this month back?”
- **C-0139** — “can i get a few more days pls.”
- **C-0179** — “need a signed DPA for procurement asap. who do i ask”

## Conversations with multiple issues in one message

- **20** — C-0001, C-0003, C-0006, C-0008, C-0011, C-0026, C-0028, C-0036, C-0042, C-0050, C-0052, C-0056, C-0057, C-0064, C-0067, C-0091, C-0094, C-0096, C-0098, C-0100
- **25** — C-0102, C-0107, C-0108, C-0116, C-0117, C-0118, C-0121, C-0122, C-0127, C-0128, C-0133, C-0134, C-0137, C-0138, C-0141, C-0149, C-0160, C-0164, C-0167, C-0175, C-0177, C-0182, C-0184, C-0185, C-0197
- **23** — C-0212, C-0217, C-0220, C-0223, C-0232, C-0234, C-0235, C-0241, C-0244, C-0249, C-0251, C-0252, C-0257, C-0258, C-0261, C-0262, C-0271, C-0277, C-0281, C-0292, C-0293, C-0295, C-0296
