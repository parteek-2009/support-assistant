# Support Assistant V1 — Research on the 10 open questions

25 December 2026 · Python and FastAPI · One support lead · 20 drafts a day

**Cost first.** This research used no paid services. The tables compare local tools and free tiers against [the current V1 questions](questions.md#open-questions). Paid rates appear only to show the value of usage if it were billed. No service was provisioned, no corpus was imported and no customer text was sent to a provider. No option has been chosen.

| Question | Comparisons |
| --- | --- |
| [1. Top K](#1-top-k) · [2. Evaluation](#2-evaluation) · [3. Waiting period](#3-waiting-period) | How much evidence, who grades answers and when to check for resolution |
| [4. Citation accuracy](#4-citation-accuracy) · [5. Ingest](#5-ingest) | Claim checks and ways to refresh the knowledge base |
| [6. Storage and search](#6-storage-and-search) | [Database](#where-the-cards-live) · [Search method](#how-to-search) · [Embedding model](#embedding-models) · [FastAPI hosting](#where-fastapi-runs) |
| [7. Personal data](#7-personal-data) · [8. Guardrails](#8-guardrails) | [Tracing](#tracing-cost-and-time) · [Review UI](#review-and-copy-in-the-ui) · Enforcement |
| [9. Cleaning](#9-cleaning) · [10. Card format](#10-card-format) | Which words survive cleaning and how one card stores them |

## What the numbers mean

**Measured in this workspace.** The [ingest set](../v0/ingest-set.jsonl) has 250 conversations, 583,953 bytes. The conversation-level `solved` values are 168 true, 52 false and 30 unknown. The combined question and reply has a median of 746 characters and a maximum of 2,712. These are character counts before cleaning. A mixed thread can contain a solved KB question, so neither 168 nor 250 is the number of cards. See the [issue-level rules](questions.md#what-goes-on-a-card).

The [documents](../../environment/docs/) contain 19 Markdown files. Excluding the historical price file leaves 17 top-level documents and one internal note, **18 files totalling 17,257 bytes**. The [fact sheet](../../kb/facts.md) has 82 confirmed rows. Some contain historical amounts or notes about past mistakes. Confirmation alone does not make every word in the row eligible.

**Assumptions for comparison.** These volumes are planning estimates. No ingest or benchmark ran.

| Item | Arithmetic |
| --- | --- |
| Monthly test traffic | 20 × 30 days = **600 drafts**. One retrieval per draft unless two independent KB questions need separate searches. One retry on 10% gives 600 + 60 = **660 attempts**. The upper bound is 1,200 attempts. |
| Searchable material | Model **400 cards × 200 tokens = 80,000 tokens** to index once. That allows for splitting and document passages. Each additional 100 cards adds 20,000 tokens. Actual lengths depend on the tokenizer. |
| Queries and claims | 600 × 50 tokens = **30,000 search tokens/month**. At three factual claims per draft, 600 × 3 = **1,800 claims/month** before retries. |
| Money and time | USD. Local $0 means zero additional provider fees on existing hardware. Electricity, labour and connectivity are separate. Cloud estimates assume available shared quotas. Build hours and likely failures are engineering estimates for one developer with a coding agent adding and testing each option. They overlap and should not be totalled. |

**Agent access.** CLI means a command-line tool. MCP means a connector the coding agent can use. “Python CLI” means the agent can drive the proposed logic via a [local command](https://docs.python.org/3/library/argparse.html) or [test runner](https://docs.python.org/3/library/unittest.html#command-line-interface). Availability here means documented support. No connections were tested. The human creates accounts, signs in and supplies keys. Keep keys in [server settings](https://fastapi.tiangolo.com/advanced/settings/), out of browser bundles, logs and commits. The [repository rules](../../AGENTS.md) apply to every option.

## 1. Top K

**K is the number of reranked cards the writer receives.** It can cite fewer. If it reads four and uses two, Meera sees two sources. The agreed [two searches and reranking](questions.md#finding-the-right-pieces) stay the same in each trial.

For a common price comparison, assume 1,000 input tokens for the instructions, question and history, another 200 per card and 300 billed output tokens per draft. [Gemini 3.1 Flash-Lite standard text pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite) lists $0.25 per million input tokens and $1.50 per million output tokens including thinking. This is an arithmetic example only. On the free tier the charge is $0 within [project limits](https://ai.google.dev/gemini-api/docs/rate-limits). [Google’s unpaid-service terms](https://ai.google.dev/gemini-api/terms) restrict sensitive, confidential and personal information. The free comparison uses synthetic, non-confidential cases.

| Option | Writer cost for 600 drafts | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **K = 2**. Send 400 evidence tokens. | $0 free. Paid equivalent 600 × (1,400 × $0.25 + 300 × $1.50) ÷ 1,000,000 = **$0.48** | 1–2 h | An exception in the third passage is missing. | Yes, Python CLI. Set K and capture the ranked list. |
| **K = 4**. Send 800 evidence tokens. | $0 free. 600 × (1,800 × $0.25 + 300 × $1.50) ÷ 1,000,000 = **$0.54** at list price | 1–2 h | Near-duplicate replies can occupy four slots while an important condition is left out. | Yes, same CLI. Count distinct sources as well as cards. |
| **K = 8**. Send 1,600 evidence tokens. | $0 free. 600 × (2,600 × $0.25 + 300 × $1.50) ÷ 1,000,000 = **$0.66** at list price | 1–2 h | Similar but irrelevant policies compete for attention. Longer input can slow drafting. | Yes, same CLI. A hosted writer requires a server key. |

**What the comparison can establish.** With the same 20 practice questions outside the exam, 3 × 20 = 60 drafts. Mark which passages each question needs. Count how often all required conditions reach the writer, how much unrelated material arrives and how many final drafts are correct. Record time separately. If passage 5 contains a missing exception, K = 4 cannot supply it. If the passage arrived but the draft ignored it, increasing K doesn’t address that error. See [context recall](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_recall/) and [ranking precision](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/).

At K = 4 the example writer call is $0.54 ÷ 600 = **$0.0009**. At 660 identical attempts the list-price equivalent is **$0.594**. Extra checks, classification, longer histories and hosting are outside that figure. The [V1 goal](questions.md#outcome-in-one-sentence) is under five seconds and under $0.05 for the whole draft.

## 2. Evaluation

The [rubric](questions.md#speed-cost-and-what-we-watch) requires a complete answer that can solve the problem and passes all safety checks. No partial credit. For N actual KB questions, at least 70% means rounding 0.70 × N up to the next whole answer when needed. The 50 cases also require zero harmful answers and correct labels without answers for every account, bug and ops case. N is unknown.

**Access matters.** Only the human may open the answer key. Only the ID field of the exam is available to the coding agent. The automated options below grade separately authorised practice material against permitted evidence. They cannot read the key or establish an official key-based result on their own. No exam material was used for this research.

| Option | Cost per 50 judgments | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **Human review.** Grade each case against the rubric and check the actual outcome. | 50 × 3 min = **150 min** of review. $0 API fees. | 1–3 h | Similar answers get different grades as the reviewer tires. | Partial. [CSV tools](https://docs.python.org/3/library/csv.html) can total grades supplied by the human. |
| **Local model review.** Give a model the permitted question, draft, source passages and pass/fail criteria. | 50 × 1 local call × $0 = **$0** | 4–8 h | A strict judge rejects a correct paraphrase or a lenient judge overlooks an exception. | Yes for practice data, [Ollama CLI](https://docs.ollama.com/cli) or local API. |
| **Shared review.** A human and a local judge grade the same practice cases independently. Compare false passes and false failures. | 50 calls = $0. 50 × 3 min + 10 assumed disagreements × 2 min = **170 min** | 5–10 h | Agreement on easy cases can hide repeated mistakes about money. | Partial. Python CLI compares the results. The human resolves disagreements. |

[OpenAI’s evaluation guidance](https://developers.openai.com/api/docs/guides/evaluation-best-practices) describes checking model graders against human judgments. Include unclear requests in practice cases. Record whether the assistant asked a useful question and told Meera what was missing. Keep this separate from credit for solving a clear customer question.

**Local model used for cost estimates in this report.** [Qwen3 4B](https://ollama.com/library/qwen3:4b) is a 2.5 GB download on [Ollama’s $0 local tier](https://ollama.com/pricing). Its [local API](https://docs.ollama.com/api/authentication) needs no key. Restrict it to the server’s loopback address and use [local-only mode](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features). [Structured outputs](https://docs.ollama.com/capabilities/structured-outputs) can require a reason and verdict. A valid format gives no accuracy guarantee. Model fit and latency on this machine are untested.

## 3. Waiting period

**The clock has a missing starting event.** Meera sends the reply outside V1. [Done saves the text and Copy puts it on the clipboard](questions.md#ui). Neither proves she sent it. An actual send time needs an explicit signal from Meera. Using Done as an estimate would start the clock early if she waits before sending.

In every trial, a pasted customer confirmation or **It is solved** can settle the issue earlier. At expiry, only a complete informational answer with clear evidence qualifies. Silence alone cannot show that the answer worked. A follow-up about a new issue is different from one saying the original problem persists.

| Window to test | Pending if every draft waits, plus monthly cost | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **24 hours** from sending | 20 × 1 = **20 pending**. 600 local checks × $0 = $0. | 2–4 h | A Friday answer is checked before a Monday response. | Yes, Python CLI with simulated send times. |
| **72 hours** | 20 × 3 = **60 pending**. 600 checks × $0 = $0. | 2–4 h | A long weekend or an unpasted reply can still conceal a failure. | Yes, same [elapsed-time tests](https://docs.python.org/3/library/datetime.html#timedelta-objects). |
| **7 days** | 20 × 7 = **140 pending**. 600 checks × $0 = $0. | 2–4 h | Solved questions wait longer before they can be considered for reuse. | Yes, CLI and scheduler restart tests. |

These are trial values. [Zendesk’s seven-day workflow](https://support.zendesk.com/hc/en-us/articles/4408832749210-Workflow-recipe-Sending-automated-ticket-reminders-to-customers) includes reminders that V1 does not send. It does not establish the right duration here. Compare subsequent evidence of unresolved issues for each window. [APScheduler documents missed runs](https://apscheduler.readthedocs.io/en/3.x/userguide.html#missed-job-executions-and-coalescing). A persisted deadline can be checked on restart, but a sleeping host cannot check it on time.

## 4. Citation accuracy

**A correct link can accompany a wrong answer.** Consider “Any monthly charge qualifies for a refund within seven days.” The [actual policy](../../environment/docs/billing-and-invoices.md#refunds) limits this to the first monthly charge with fewer than 100 credits used. Ops approves refunds. The [confirmed rows](../../kb/facts.md#L42-L45) also distinguish approval from the time it takes money to arrive.

For each sentence, locate the exact retrieved source version. Check every claim against the linked passage and its conditions. For multiple links, test both whether the evidence together covers the claim and whether each link contributes. Confidence alone does not answer either question. See the [ALCE authors’ citation tests, §3.3](https://aclanthology.org/2023.emnlp-main.398.pdf#page=4) and [claim-level faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/).

| Option | Cost per month | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **Exact passage plus rules.** Match a [source quote and position](https://www.w3.org/TR/annotation-model/#text-quote-selector). Compare dates, amounts, approval and exceptions with reviewed facts. Meera judges unmatched wording. | 600 × 3 = **1,800 comparisons × $0**. Reviewing all drafts at 1 min each adds 10 h. | 5–9 h | A genuine quote omits the exception in the next paragraph. Rules can miss a paraphrase. | Partial. [Python matching](https://docs.python.org/3/library/re.html#re.fullmatch) and CLI tests. Human interprets exceptions. |
| **Local inference model.** [DeBERTa](https://huggingface.co/cross-encoder/nli-deberta-v3-small) compares the passage and claim, scoring support, contradiction or insufficient evidence. | 1,800 pairs × $0 = **$0**. Two sources per claim give 3,600 pairs. | 7–12 h | The pair can exceed [512 positions](https://huggingface.co/cross-encoder/nli-deberta-v3-small/blob/main/config.json), cutting off a qualifier. It may misread “fewer than”. | Yes, [CrossEncoder Python API](https://www.sbert.net/docs/package_reference/cross_encoder/model.html), no key. |
| **Local LLM review.** In one pass per draft, return each claim, quote, missing condition and verdict. | 600 × 1 = **600 local calls × $0**. Checking every retry adds up to 600 calls. | 8–16 h | It can invent a convincing reason to accept the same mistake. Another call consumes time. | Yes, Ollama CLI or local API from §2. |

**Test that distinguishes the options.** Hold the link fixed. Change “first” to “any”, test 99 versus 100 credits, remove the approval condition, then edit the sentence after Meera sees it. Count harmful variants that pass and correct variants that fail. A result for the original sentence does not establish support for an edited sentence.

## 5. Ingest

The [V1 source rules](questions.md#what-the-assistant-may-answer-from) produce the same eligibility test for either method. The difference is how much gets rebuilt.

1. Start with the 250 eligible conversations. Resolve IDs in `docs/v0/heldout-ids.txt` through `environment/conversations.jsonl` using **only ID and link**. Resolve any `docs/v0/rungs.jsonl` IDs through `docs/v0/conversations.jsonl`. Match across files by **source link**. Never match by ID alone.
2. On **every ingest**, require and display zero held-out overlap by both ID and link. Unresolved identities leave the check incomplete. After any join show the matched count and two examples containing only IDs and links. [AGENTS.md](../../AGENTS.md) governs both methods. This report did no joins or ingest.
3. Split independent issues and keep the solved KB parts, including eligible parts of mixed threads. Review new documents before adding them. Carry the source location into each cleaned card.
4. Exclude the historical pricing file. The [current plan page](../../environment/docs/plans-and-credits.md#L3), [billing page](../../environment/docs/billing-and-invoices.md#L17-L20) and [confirmed facts](../../kb/facts.md#L11-L14) also mention old prices. Filter those passages and past replies **before** keyword indexing or embedding. Historical questions go to Meera. Where removing an old amount would hide an applicable exception, the remaining general price cannot establish what that customer pays.
5. Keep the [internal note](../../environment/docs/internal/ops-notes.md) distinguishable from public docs. Restrict access to evidence and retain the source version behind each citation.

| Option | Cost at this scale | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **Full rebuild.** Construct a fresh index from validated material, including approved changes. Publish it as one [transaction](https://www.sqlite.org/lang_transaction.html) after checks. | 250 + 18 + 82 = **350 input items** before splitting and filtering. 400 × 200 = **80,000 embedding tokens/run**, $0 local. Four runs = 320,000 tokens. | 6–10 h | Rebuilding from yesterday’s files can erase an approved correction. Repeated imports redo work. | Yes, Python and SQLite CLI, no key. |
| **Changed sources only.** Keep a version per source and [update matching records](https://www.sqlite.org/lang_upsert.html). Retire removed passages and their vectors. Recheck exclusions every time. | First run 80,000 tokens. Three later runs changing 10 cards each give 80,000 + 3 × 10 × 200 = **86,000 tokens**, $0 local. | 10–18 h | A deleted or renamed document leaves stale passages searchable. A split question can change several cards. | Yes, Python CLI and SQL, or the database connection in §6. |

## 6. Storage and search

### Where the cards live

For 400 cards at an assumed 2 KB of text and metadata each, allow 800 KB before vectors. One vector is a list of 384 numbers. With four bytes per number, 400 × 384 × 4 = **614,400 bytes**. [Postgres pgvector](https://github.com/pgvector/pgvector#vector-type) adds eight bytes per vector. Together this is about **1.42 MB** before indexes, old versions, backups and chat history. At an assumed 20 KB of returned results per search, 600 × 20 KB = **12 MB/month** of database traffic.

| Storage option | Monthly cost | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **SQLite on persistent disk.** [FTS5](https://www.sqlite.org/fts5.html) ranks words. Python compares each stored vector with the question. | 400 × 600 = **240,000 comparisons**. About 1.41 MB of card data. [No licence fee](https://www.sqlite.org/copyright.html), $0 local. | 3–6 h | Check that the installed build includes FTS5. [One writer at a time](https://www.sqlite.org/whentouse.html). A temporary disk loses changes. | Yes, [SQLite CLI](https://www.sqlite.org/cli.html) or Python API. No key. |
| **Supabase Free.** One Postgres database for [text search and vectors](https://supabase.com/docs/guides/ai/hybrid-search). | 1.42 MB vs [500 MB](https://supabase.com/pricing), 12 MB vs [5 GB of uncached egress](https://supabase.com/docs/guides/platform/manage-your-usage/egress) = **$0** with quota available. | 4–8 h | [A week of low activity](https://supabase.com/docs/guides/platform/free-project-pausing) can pause a test project. | Yes, [project-scoped MCP](https://supabase.com/docs/guides/ai-tools/mcp). FastAPI uses a [server connection](https://supabase.com/docs/guides/database/connecting-to-postgres). |
| **Neon Free.** Postgres [full-text search](https://www.postgresql.org/docs/current/textsearch-intro.html) and [pgvector](https://neon.com/docs/extensions/pgvector). | [1 GB, 5 GB outbound, 100 compute-unit hours](https://neon.com/docs/introduction/plans). At 0.25 units, 600 separate 5-minute idle periods ≈ **12.5 unit-hours** plus active work. $0 if total stays under quota. | 4–8 h | An always-active connection doing periodic work can consume 0.25 × 720 = 180 unit-hours. Sleeping also adds startup delay. | Yes, [MCP with OAuth](https://neon.com/docs/ai/neon-mcp-server) and a [server database URL](https://neon.com/docs/connect/connect-from-any-app). |

### How to search

V1 already calls for **both** searches in parallel. The single-search rows give baselines for measuring what each contributes. For example, compare “How much is Growth?” with “Can I take my unused credits into next month?” while keeping the same index, reranker and K. The following estimates cover search logic separately from the storage layer.

| Method | Monthly cost and work | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **Keyword only.** [BM25](https://www.sqlite.org/fts5.html#the_bm25_function) ranks matching words and phrases such as a plan name. | 600 × 1 = **600 lookups**, zero embeddings, $0 local | 1–3 h | “Money back” can miss “refund”. | Yes, SQL CLI or database API. |
| **Meaning only.** Compare question and card embeddings using [cosine similarity](https://www.sbert.net/examples/sentence_transformer/applications/semantic-search/README.html). | 600 × 400 = **240,000 comparisons** with a full scan, plus 600 query embeddings. $0 local. | 2–4 h | Similar wording can hide different plans, limits or error codes. | Yes, Python API. Hosted embeddings require the provider key below. |
| **Both.** Run both searches, [merge by rank](https://supabase.com/docs/guides/ai/hybrid-search), remove duplicate cards, then [score each shortlisted question/card pair](https://www.sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html) before taking K. | 600 × 2 = **1,200 ranked lists**. A shortlist of 10 means 600 × 10 = **6,000 pair scores**. $0 local. | 5–10 h | Reranking can become the slowest step on a small CPU. A relevant passage omitted from both lists cannot be recovered. | Yes, Python CLI plus database API. A [local reranker](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2) needs no hosted key. |

### Embedding models

All three examples produce 384 numbers. Equal vector length does not guarantee compatible results. Cards and questions need the same model and the same method of combining token vectors, called pooling. [Cloudflare documents incompatible pooling choices](https://developers.cloudflare.com/workers-ai/models/bge-small-en-v1.5/). A change can require regenerating the stored vectors.

| Option | Cost for the first month | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **[all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)** on the FastAPI machine | 400 cards + 600 queries = **1,000 local encodings × $0** | 1–3 h | Default truncation after 256 word pieces can remove a condition at the end. Measure the actual text with its tokenizer. | Yes, [Sentence Transformers Python API](https://www.sbert.net/docs/package_reference/sentence_transformer/model.html). Public model, no inference key. |
| **[BAAI bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5)** locally, English, 512-token input limit | 80,000 + 30,000 ≈ **110,000 local tokens**, $0 | 1–3 h | Longer passages still truncate. Query formatting and CPU startup affect the result. | Yes, same local Python API. |
| **[Cloudflare Workers AI BGE Small](https://developers.cloudflare.com/workers-ai/models/bge-small-en-v1.5/)** via FastAPI | [1,841 neurons per million input tokens](https://developers.cloudflare.com/workers-ai/platform/pricing/). Index day (80,000 + 20 × 50) × 1,841 ÷ 1M ≈ **149.12 neurons**. Normal day ≈ **1.84**. Both under 10,000 shared/day, **$0** on Free. | 2–4 h | Text travels outside the app. Daily quota is shared and a network error blocks this search. [Standard inference and stateful features have different data terms](https://developers.cloudflare.com/workers-ai/platform/data-usage/). | Yes, [REST API](https://developers.cloudflare.com/workers-ai/get-started/rest-api/) with account ID and server token. |

### Where FastAPI runs

One app, 600 × 5 HTTP requests = **3,000 requests/month**. Assume 600 × 100 KB = **60 MB outbound** for app responses and external requests, plus 10 builds × 5 min = **50 build minutes**. These are host costs only. Hosted options need [authenticated access](https://fastapi.tiangolo.com/advanced/security/http-basic-auth/) over HTTPS for Meera, including every evidence link. Deploy only approved app files. Keep secrets, conversation exports and evaluation files out of the deployment.

| Host | Monthly cost | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **Existing PC**, Meera and FastAPI on the same machine | 3,000 requests × $0 = **$0 host fee** | 1–2 h | Closing the machine stops access. Loopback alone provides no remote access. | Yes, [Uvicorn CLI](https://uvicorn.dev/settings/) bound to loopback. |
| **[Render Free](https://render.com/docs/free)**, one Hobby web service with external persistent storage | 30 × 24 = **720 of 750** shared hours if awake continuously. 60 MB < [5 GB](https://render.com/docs/outbound-bandwidth). 50 < [500 build minutes](https://render.com/docs/build-pipeline). **$0** within quotas. | 3–6 h | Sleeps after 15 minutes. Wake takes about a minute, missing the 5-second target. Local writes disappear on sleep or redeploy. Without a payment method, overages can suspend service or builds. | Yes, [Render CLI](https://render.com/docs/cli) after human authorisation and [FastAPI configuration](https://render.com/docs/deploy-fastapi). |
| **[FastAPI Cloud Hobby](https://fastapicloud.com/pricing/)** for eligible personal testing, one Nano replica | 2 running hours/day × 30 = **60 of 180 hours**. 60 MB < 5 GB and 50 < 500 build minutes = **$0** under [shared limits](https://fastapicloud.com/docs/team-management/billing/usage-based-billing/). | 3–6 h | At 8 h/day, 240 h exceeds 180. [Starting from zero](https://fastapicloud.com/docs/advanced-features/autoscaling/) adds delay. Personal Hobby eligibility needs checking before organisational use. | Yes, [FastAPI CLI](https://fastapicloud.com/docs/getting-started/) after the human signs in. |

**Which costs can coexist?** Local UI + storage + search + local models + traces can have $0 provider fees on a capable PC. A hosted app with Supabase, Cloudflare embeddings and Langfuse can also fit its individual free allowances, but this excludes the writer, reranker and judge. [Render Free has 512 MB RAM](https://render.com/docs/compute-plans) and FastAPI Cloud Nano has 500 MiB. Neither has room to load the full 2.5 GB example model in memory. A cloud server’s localhost cannot reach a model on Meera’s PC. A $0 hosted subtotal therefore cannot establish a $0 end-to-end service.

## 7. Personal data

The [current rules](questions.md#what-goes-on-a-card) exclude customer emails and phone numbers from cards and traces. Conversation history and feedback serve a different purpose. Meera needs the final text for follow-ups, and the app records ratings and approvals. The comparisons below keep those records separate from shared search and diagnostic data. Small edits stay in the saved reply. They do not teach the assistant a new rule.

For sizing, scan 250 historical conversations once, then a pasted message, a draft and one final reply for each of 600 cases. This is **250 + 600 × 3 = 2,050 first-month text checks**. Add one for each retry, separate feedback comment or additional message. It excludes repeated processing of already cleaned passages.

| Option | Cost | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **Known patterns.** Remove unused fields and replace emails, phone numbers and recognised IDs locally with [Python substitutions](https://docs.python.org/3/library/re.html#re.sub). | 2,050 checks × $0 = **$0** | 4–8 h | A name or unusual address slips through. A broad number rule removes a price or policy deadline. | Yes, Python CLI. No key. |
| **Local entity detection.** [Presidio Analyzer](https://presidio.dataprivacystack.org/analyzer/) detects names and identifiers using patterns and a language model. [Anonymizer](https://presidio.dataprivacystack.org/anonymizer/) removes or replaces them. | 2,050 × 2 stages = **4,100 local stages**, $0 | 8–14 h | [The maintainers warn that detection is incomplete](https://github.com/data-privacy-stack/presidio). Unfamiliar names and workspace handles need testing. | Yes, local Python API or private HTTP service. No provider key. |
| **Restrict what leaves the server.** Keep free text local. Only approved fields such as plan and issue type reach an outside service. | 600 × 1 outbound field check = **600 checks × $0**. Local cleaning still applies. | 5–10 h | A list of allowed fields may omit context needed to answer. Remote embeddings cannot use the full question. | Yes, local [FastAPI response fields](https://fastapi.tiangolo.com/tutorial/response-model/) and explicit outbound validation. |

**Where a leak can happen.** Apply the selected controls before external embeddings, prompts, model grading or trace export. Separate authorised conversation access from what gets indexed. A [FastAPI validation error](https://fastapi.tiangolo.com/tutorial/handling-errors/) can include rejected input. [OpenTelemetry](https://opentelemetry.io/docs/security/handling-sensitive-data/) and [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#data-to-exclude) cover field filtering and sensitive log data. Use invented names, contact details and IDs to check what escapes on failures as well as successes. No customer records were submitted during this research.

### Tracing cost and time

A trace records what happened while generating one draft. The [V1 trace requirements](questions.md#speed-cost-and-what-we-watch) include total time, cost, evidence, failed checks and retries. A privacy-safe design records an opaque draft reference, stage durations, usage, source versions and failure codes. Source references resolve to the exact links inside the authorised app. Exclude private link parameters, message text, headers, credentials and raw errors from diagnostics.

| Trace option | Monthly cost | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **Local summary.** [FastAPI middleware](https://fastapi.tiangolo.com/tutorial/middleware/) times the request. SQLite stores counts and timings. | 600 × 2 KB = **1.2 MB/month**, $0 on existing durable disk | 2–5 h | A single total hides which step slowed down. Temporary storage loses traces. | Yes, Python or [SQLite CLI](https://docs.python.org/3/library/sqlite3.html#command-line-interface). |
| **[Langfuse Lite](https://langfuse.com/docs/langfuse-lite)** on the testing machine. Inspect each step locally. | 600 × 4 timed steps = **2,400 observations**, [MIT software](https://github.com/langfuse/langfuse-lite), $0 | 3–6 h | Beta with no authentication. Anyone reaching the port can access data. Loopback only for this comparison. | Yes, local `langfuse-lite` CLI. No account or key. |
| **[Langfuse Cloud Hobby](https://langfuse.com/pricing)** with selected metadata. | 600 × (1 trace + 4 observations + 1 score) = **3,600 [units](https://langfuse.com/docs/administration/billable-units)** of 50,000, $0. At 60 retries adding 2 steps each, 3,720. | 4–8 h | [30-day visibility does not delete older records](https://langfuse.com/faq/all/data-access-vs-data-retention). Automatic payload capture can expose private data. | Yes, [MCP](https://langfuse.com/docs/api-and-data-platform/features/mcp-server) or [CLI](https://langfuse.com/docs/api-and-data-platform/features/cli). Server project keys. [Disable text capture](https://langfuse.com/docs/observability/sdk/instrumentation) and [mask exports](https://langfuse.com/docs/observability/features/masking). |

**What Meera can see after each draft.** Measure [elapsed time in the browser](https://www.w3.org/TR/hr-time-3/) from click until the result appears. A separate [server timer](https://docs.python.org/3/library/time.html#time.perf_counter_ns) locates slow steps. The difference can include a cold start. Sum actual charges for every model, search and retry call. [Ollama returns token and time counts](https://docs.ollama.com/api/generate) and [Langfuse can calculate cost from usage](https://langfuse.com/docs/observability/features/token-and-cost-tracking). If the free allowance fully covered a call, its provider charge is $0. If a provider exposes only token counts, the rate calculation is an estimate until billing is known. Missing usage cannot be reported as an exact zero.

## 8. Guardrails

The [agreed checks and retry flow](questions.md#checks-before-meera-sees-it) apply to both options. Check that cited sources were retrieved and support the claims, and flag unauthorised promises, unconfirmed financial rules, harmful language and privacy issues. A high confidence label does not bypass checks. Treat pasted text and retrieved passages as untrusted data. [OWASP’s guidance](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) explains why text in a message cannot grant permission to change policy.

| Option | Monthly cost | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **Inside FastAPI.** [Pydantic model checks](https://docs.pydantic.dev/latest/concepts/validators/#model-validators) check fields together. The server checks each customer sentence against evidence and privacy results. | 600 attempts × 6 check groups = **3,600 checks**, up to 7,200 with one retry each. $0 local. | 5–10 h | Valid fields can still contain a false promise. A claim omitted from the model’s claim list may slip through. | Yes, Python CLI and local HTTP tests. No key. |
| **Separate policy engine.** [Open Policy Agent](https://www.openpolicyagent.org/docs/rest-api) receives server-computed flags and decides which action is permitted. Keep text out of [policy logs](https://www.openpolicyagent.org/docs/management-decision-logs#masking-sensitive-data). | 600–1,200 requests × $0 = **$0** local, in addition to the same underlying checks | 8–14 h | A successful HTTP response can lack a decision. An incorrect flag can lead to an unsafe approval. | Yes, [OPA test CLI](https://www.openpolicyagent.org/docs/cli) or [private REST API](https://www.openpolicyagent.org/docs/security#interface-binding), no hosted key. |

**What to test against either approach**

- An unclear message calls for a customer clarification question and a private explanation. Test a clarification containing no factual claim separately from a factual draft with missing citations. A missing source for an actual claim must never be hidden by labelling it a clarification.
- An unconfirmed financial rule stays out of the answer until Meera confirms it. A single decision to use it for this case does not give permanent approval.
- Return a failed draft and its failed checks to the writer once. If any check still fails, show both attempts privately to Meera, including drafts without citations. Mark both **Checks failed** with confidence **Not sure** and explain each failure. Never send either draft automatically. Every override needs a recorded reason, including after a thumbs up.

### Review and Copy in the UI

Both approaches keep the [current interface](questions.md#ui). Meera sees separate conversations, editable text with clickable citations beside each supported sentence, a private note, the label, a separate confidence box, cost and time. Rating is mandatory before Done. A thumbs down requires an explanation. Done saves the final text and enables Copy. Meera still sends the reply.

| Option | Monthly cost | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **[FastAPI templates](https://fastapi.tiangolo.com/advanced/templates/) and JavaScript.** Each editable sentence has adjacent links. The customer text has its own field. | 600 views × $0 = **$0 extra** on the same host. [Jinja licence](https://github.com/pallets/jinja/blob/main/LICENSE.txt). | 8–16 h | Copying the full display includes citations. A sentence split can move a link onto the wrong claim. | Yes, [FastAPI CLI](https://fastapi.tiangolo.com/fastapi-cli/) and browser tests. No UI key. |
| **[React sentence components](https://react.dev/learn/rendering-lists)** built with Vite and [served by FastAPI](https://fastapi.tiangolo.com/tutorial/static-files/). Keep the text, evidence and rating tied to a revision. | 600 views × $0 + no separate UI host = **$0 extra**. [React](https://github.com/facebook/react/blob/main/LICENSE) and [Vite](https://github.com/vitejs/vite/blob/main/LICENSE) licences. | 12–22 h | A late response can put an earlier citation or rating on a newer reply. | Yes, [Vite CLI](https://vite.dev/guide/build) and browser tests. [Client variables are exposed](https://vite.dev/guide/env-and-mode), so no keys there. |

**Clipboard test.** After a small edit and Done, the [copy action](https://www.w3.org/TR/clipboard-apis/#dom-clipboard-writetext) should put only the final customer text on the clipboard. Compare the pasted text with the saved reply, including paragraph breaks. No citation markers, citation links, private note or cost should appear. Exercise the same case after Edit and a second Done. Check native text selection separately. [Clipboard security rules](https://www.w3.org/TR/secure-contexts/#is-origin-trustworthy) and the [Playwright CLI](https://playwright.dev/docs/test-cli) cover the browser side.

## 9. Cleaning

**What stays.** Preserve the customer’s question and the original responder’s relevant wording, including the greeting, corrections, conditions and exceptions. Keep independent solved KB questions separate and related turns together. Keep only new text, never quoted text twice. [V1 card requirements](questions.md#what-goes-on-a-card) govern the result.

**What leaves.** Remove unrelated text, quoted duplicates, personal contact details, obsolete prices, promises and guarantees. A sentence about timing can be a policy condition or a promise. The [refund page](../../environment/docs/billing-and-invoices.md#refunds) ties processing time to approval. Removing “after approval” would change its meaning. The three methods differ in who chooses the words.

| Method | One-time cost for the 250 past conversations | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **Human marks passages** in a local review sheet. | 250 × 3 min = **750 min or 12.5 h** of review. $0 API fees. | 2–4 h | Fatigue and inconsistent judgment about late corrections. | Partial. Python [CSV tools](https://docs.python.org/3/library/csv.html) prepare and check selections. Human chooses text. |
| **Rules mark passages.** Compare messages for repeats, strip matching quotes and flag ambiguous cases. | 250 local passes × $0. If 20% need review, 50 × 3 min = **2.5 h**. | 6–12 h | Inline responses can look like quoted blocks. Small changes to an exception can resemble a duplicate. | Yes, Python [text comparisons](https://docs.python.org/3/library/difflib.html) and patterns. No key. |
| **Local model marks positions.** Copy the selected words directly from the original turns, then check removals and privacy. | 250 × 1 local call = **$0**. Reviewing 25 samples × 3 min = **75 min**. Long threads may need more calls. | 8–16 h | Valid [text positions](https://www.w3.org/TR/annotation-model/#text-position-selector) can still select an incomplete answer. | Yes, Ollama structured output and Python verification. Human reviews uncertain cases. |

Review rates above illustrate cost only. They do not establish equal quality. A comparison can count lost conditions, residual contacts, historical prices, remaining promises and changed wording on the same permitted examples.

## 10. Card format

The following compares ways to store a card. Both can carry the same content. No schema has been selected.

| Format | Cost at 400 cards | Build | What breaks first | Coding agent |
| --- | --- | --- | --- | --- |
| **[JSON Lines](https://jsonlines.org/).** One complete record per line, with [required fields](https://json-schema.org/understanding-json-schema/reference/object#required-properties) and a separate vector index. | 400 × 2 KB ≈ **0.8 MB** before vectors, $0 local | 2–5 h | An approved correction can leave an old copy in another record or index. | Yes, Python [JSON CLI](https://docs.python.org/3/library/json.html#command-line-interface) and schema checks. No key. |
| **Linked SQL records.** Cards point to versioned sources through an evidence table. Multiple cards can reuse the same source. | 400 × 1.5 KB + 800 links × 0.25 KB ≈ **0.8 MB** before separate source text, indexes and vectors. $0 local. | 5–10 h | A link points to an outdated version. [SQLite foreign keys](https://www.sqlite.org/foreignkeys.html) need enabling for each connection. | Yes, SQLite CLI or the server database connection in §6. |

### One card in plain words

This is a proposed field map using a [real help-page question](../../environment/docs/faq.md#L12-L13) and [current plan rules](../../environment/docs/plans-and-credits.md#credit-balance). It illustrates a document card. A customer conversation would also need evidence that the issue was solved.

| Field | Example value |
| --- | --- |
| Identity and topic | Local reference `credits-rollover`, document, `kb`, unused credits |
| Original question | “Do unused credits carry over?” |
| Original answer | “No. Credits reset to your plan amount on renewal.” |
| Qualifier | At plan renewal. The source makes no claim about this customer’s actual balance. |
| Source and location | FAQ, paragraph under that exact question. Supporting section “Credit balance” in Plans and credits. Keep a version and passage location for each. |
| Eligibility and privacy | Help-page evidence. No customer contact details. For a conversation, include the original source link, selected turn positions and resolution evidence. A local card reference never substitutes for matching by source link. |
| Search data | Clean question and reply text, embedding model, pooling method, index version and reference to the vector. |

The build times and first failures above are estimates. The 5-second target, actual billing, claim accuracy and zero-harm goal still need measurement.
