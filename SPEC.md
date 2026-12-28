# Larkline Support Assistant · V1

**Draft for human review.** No approval has been recorded. Meera controls what reaches the customer.

[Requirements](#functional-requirements) · [Five checks](#five-deterministic-checks) · [Service outages](#service-outages) · [Time budget](#time-budget) · [Cost](#cost-at-the-planning-volume) · [Acceptance tests](#acceptance-criteria) · [Open questions](#open-questions)

## Problem

Meera normally waits for Kabir or Tara. Some questions already have an answer in the knowledge base (KB). V1 targets the cases she can answer from evidence. In V0, 114 of 300 conversations (38%) were KB cases. In 68 of 300 (22.7%), one message or call turn contained multiple requests. Seven Ops cases were mislabelled as KB. That mistake could turn a request for a decision into an unauthorised promise. [V0 L18–22](docs/v0/data-report.md#L18-L22) · [V0 L28](docs/v0/data-report.md#L28) · [Log L20](build-log.md#L20)

**V1 outcome.** “When Meera pastes a `kb` question, she gets a cited draft in under 5 seconds, for under $0.05 per draft.” [Log L58](build-log.md#L58) The [time target](#time-budget) covers normal drafts with the app running. The [cost target](#cost-at-the-planning-volume) covers AI usage including retries.

The wider business goal is “More than 50 % of Meera's questions get a reply in under 45 minutes, and the assistant never tells a customer something false that costs money.” [Log L26](build-log.md#L26) Draft time measures the assistant’s speed. Meera sends outside the app, so saving a reply cannot prove when a customer received it.

## Users

**Meera** is Larkline’s support lead and the person using Vesper. Customers see only the reply she chooses to send. Kabir owns product facts and Tara owns billing facts. A refund decision belongs to Ops. “Meera reviews, edits and sends the reply herself.” Brief L25 · [Decisions L9](docs/v1/questions.md#L9) · [Decisions L119](docs/v1/questions.md#L119)

### How to read the evidence

Each numbered item has an adjacent quotation. **Interview** links to the owner’s words. **Log** links to recorded decisions. **Brief** refers to the owner’s pasted Larkline V1 brief, **Request** to the current instructions, and **UI review** to the pasted design discussion. Chat line numbers refer to those supplied texts. Short approvals are paired with the decision reviewed. Source line numbers refer to the project at drafting time. **Rules** are the owner’s repository instructions.

The [product decisions](docs/v1/questions.md), [screen notes](docs/v1/ui.md) and [clickable mockup](mock/README.md) clarify the examples. Later decisions supersede earlier brainstorming. [Research](docs/v1/research.md#what-the-numbers-mean) provides estimates and alternatives. The [latest decisions](build-log.md#L229-L243) cover timing, outages, monthly usage and safety testing.

## Functional requirements

### From customer message to draft

- FR-1: **Protect the whole app.** Require the passcode before showing conversations, replies, sources or private feedback. Use one passcode field. Logging out returns Meera to the locked screen. [UI L20–26](docs/v1/ui.md#L20-L26)
  > “a passcode on the whole app” Request · “lets keep passcode for now” UI review L296 · “yeah i like the additional ones as well” UI review L795 (navigation and search)

- FR-2: **Keep conversations separate.** Start a new conversation or find a previous one by title or customer message. Use only that conversation’s earlier questions and final replies for follow-ups. Preserve the original draft separately. [Decisions L11](docs/v1/questions.md#L11) · [UI L27](docs/v1/ui.md#L27)
  > “each conversation, like each tab, will have its own context saved there.” [Interview L169](transcripts/v1.md#L169) · “We should have the context of what Meera sends to that customer.” [Interview L177](transcripts/v1.md#L177)

- FR-3: **Understand before searching.** Luna reads the message and history. For an unclear request, draft a question for the customer and explain privately what is missing. Once clear, label each issue `kb`, `account`, `bug` or `ops`. Rewrite the search query for a KB issue. [Decisions L13](docs/v1/questions.md#L13)
  > “Luna understands and rewrites the search query” Brief L64 · “I want the assistant to write a question Meera can send to the customer and explain privately what’s missing and why it can’t answer yet.” [Log L94](build-log.md#L94)

- FR-4: **Test mixed messages.** Test how well Luna recognises independent requests without being told how to split them. Try parallel searches for independent KB issues and keep dependent context together. Answer only supported KB parts. Explain any unanswered parts privately. [Decisions L15–28](docs/v1/questions.md#L15-L28)
  > “we should split the queries, and it will go in parallel.” [Interview L207](transcripts/v1.md#L207) · “only in the private thing” [Interview L216](transcripts/v1.md#L216) · “I think we should do an experiment to see whether the agent or our LLM is autonomously doing that or not.” [Interview L232](transcripts/v1.md#L232)

- FR-5: **Know when to stop.** For each issue outside V1’s scope or requiring human investigation, intervention or a decision, assign the appropriate label (`account`, `bug` or `ops`). Show Meera the label and briefly explain in private why Vesper cannot handle the issue. Do not suggest possible causes, troubleshooting steps or solutions, or tell Meera what to do. Leave the issue out of the customer reply. For mixed messages, answer only the supported `kb` questions. If no evidence settles a KB question, say **Not sure** and leave that part for Meera. [Decisions L74](docs/v1/questions.md#L74)
  > “Every account, bug and ops question correctly labelled and left unanswered.” Brief L35 · “if the thing is not in the KB itself, it should definitely not produce a draft.” [Interview L362](transcripts/v1.md#L362)

- FR-6: **Retrieve evidence.** Run BM25 and exact cosine search independently in parallel for each KB query. Merge the two ranked lists, deduplicate by card and rank by Reciprocal Rank Fusion (RRF). Give Terra the top eight. [Decisions L65–68](docs/v1/questions.md#L65-L68)
  > “Independent keyword and semantic searches in parallel” Brief L65 · “Merge, deduplicate and rank using RRF” Brief L66 · “we have already decided that its 8” UI review L77

- FR-7: **Use confirmed facts only in Terra’s prompts.** Luna receives the customer message and conversation history without the fact sheet. Terra receives the message, history, Luna’s output, the top eight cards and all 82 confirmed rows from `kb/facts.md` verbatim. Include those rows again on Terra’s retry. Exclude the eight unconfirmed rows. [Decisions L32](docs/v1/questions.md#L32)
  > “so it will go in terra right? no luna” Owner clarification · “Facts in every Terra prompt: 82 confirmed rows from `kb/facts.md`, about 3,232 tokens.” [Log L144](build-log.md#L144)

- FR-8: **Apply the correct policy.** Use confirmed facts for current prices, trial length and refund rules. Keep historical prices out of searchable cards. Retain historical exceptions in the confirmed prompt rows. Instruct Terra to use $129/month for a new Growth subscription and leave old-price questions to Meera. [Decisions L59](docs/v1/questions.md#L59) · [Log L175](build-log.md#L175)
  > “All 82 confirmed rows of kb/facts.md go into Terra's prompt exactly as written, including historical pricing exceptions.” Brief L98 · “Meera can answer questions about old prices herself.” [Log L93](build-log.md#L93)

  **Apply the rule to the customer’s situation.** For a supported `kb` question, cite the confirmed product rule and explain what it means for the action the customer described. Use only details the customer supplied in this conversation to decide which conditions apply. If a condition is unknown, state it explicitly with “if”. Never infer the customer’s account state or the cause of an error from a similar case. For issues that require investigation or a human decision, follow FR-5.
  > “keep that first dry run as an example” · “it should not make any assumption as well” Owner clarification after Step 39

### Evidence and trust

- FR-9: **Make the reply checkable.** Show the editable reply, question label, confidence and separate private note. Put clickable citations beside each supported sentence. Cite only supporting cards or confirmed facts. Open the source with the exact quote highlighted in context. Meera checks whether it supports the claim. V1 has no automated semantic verification. [UI code L48–61](mock/src/main.tsx#L48-L61) · [UI L39](docs/v1/ui.md#L39)
  > “It generates an editable draft with clickable citations, a private note, a label and confidence level.” Brief L23 · “Highlight the exact supporting words when Meera opens a citation.” [Log L195](build-log.md#L195)

- FR-10: **Expose the search results.** Show each retrieved card and mark whether the original reply cites it. Keep confirmed fact citations clickable separately. At widths up to 1,100 px, **Sources** opens the cards and timings together. [UI L39–47](docs/v1/ui.md#L39-L47)
  > “Meera can inspect all eight cards sent to Terra in a right-hand panel.” [Log L189](build-log.md#L189) · “yeah keep this as well” UI review L842 (mobile layout)

- FR-11: **Simple confidence.** Terra gives High, Medium or Low with its draft and explains uncertainty privately. No separate scoring call, vote or agreement thresholds. When evidence cannot settle the question, show **Not sure** and leave that part unanswered. [Decisions L78–87](docs/v1/questions.md#L78-L87)
  > “High, Medium and Low confidence levels.” Brief L137 · “I also simplified confidence assessment and failed-draft handling.” [Log L225](build-log.md#L225)

- FR-12: **Unconfirmed financial rules.** Show **Not sure** and privately explain what the confirmed facts leave out. Leave the financial question for Meera to handle with Tara. Do not draft an answer or offer an in-app exception, even if past replies agree. [Decisions L91–95](docs/v1/questions.md#L91-L95)
  > “I cannot just give it because it is an unconfirmed rule.” [Interview L388](transcripts/v1.md#L388) · “We cannot guess the price.” [Interview L275](transcripts/v1.md#L275) · [Scope decision](build-log.md#L225)

### Five deterministic checks

Apply all five checks after each Terra draft. Compare the evidence quotation with the source text. Terra may paraphrase the customer-facing sentence.

- FR-13: Resolve every citation against the evidence available for that draft.
  > “Every citation ID must belong to a retrieved card or confirmed fact.” [Log L152](build-log.md#L152)

- FR-14: Require an exact source match for each evidence quote.
  > “Every quotation must exist word for word in its source.” [Log L153](build-log.md#L153)

- FR-15: Check the reply against all 15 patterns below. Account for contractions, case, changing deadlines and durations, and negations such as “not guaranteed.” [Log L171–173](build-log.md#L171-L173)
  > “The reply must not contain prohibited promises.” [Log L154](build-log.md#L154) · “the five checks and my promise list from build-log.md” Request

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

Source of the patterns · [Log L158–169](build-log.md#L158-L169)

- FR-16: Check every dollar amount in the reply. This check alone cannot decide whether a price applies to this customer.
  > “Every dollar amount must exist in the confirmed facts.” [Log L155](build-log.md#L155) · “both $99 and $129 exist in the confirmed facts.” [Log L175](build-log.md#L175)

- FR-17: Check that an answer contains a citation. A clarification or an explicit abstention makes no unsupported factual claim.
  > “Every answer must have at least one citation unless the assistant is unsure.” [Log L156](build-log.md#L156) · “Inline clickable citations beside supported sentences.” Brief L135

- FR-18: **Retry once.** Tell Terra which checks failed and request one correction. If it passes, show the corrected draft and explain the change privately. If the correction fails, show only the final failed draft in private chat, even without a citation. Include the reason, **Checks failed** and **Not sure**. After a retry, keep only the second AI draft in Neon and trace both attempts under NFR-6. [Decisions L101–103](docs/v1/questions.md#L101-L103)
  > “If any check fails, tell Terra what failed and retry once.” [Log L179](build-log.md#L179) · “If it failed again, that should be the limit.” [Interview L406](transcripts/v1.md#L406) · “If both fail, we will store both. If one fails and one passes, we will store both, so we are storing both in Langfuse.” Owner clarification [Log L245–249](build-log.md#L245-L249)

- FR-19: **Keep failed content private.** If both attempts fail, save the second draft and its reason privately in Neon without waiting for Done. Keep it read-only and out of the final replies used for follow-ups. There is no attempt selector, override, Edit, Done or Copy action for it. Meera handles the reply herself. The conversation remains available for follow-ups. [UI L53](docs/v1/ui.md#L53)
  > “Keep it read-only. Meera handles the case herself.” [Log L179](build-log.md#L179) · [Scope decision](build-log.md#L225) · “If both attempts fail, Neon will preserve the final failed draft and its reason privately.” [Log L249](build-log.md#L249)

### Review, feedback and follow-ups

- FR-20: **Rate in place.** Put thumbs, Edit and private chat on the draft screen. A thumbs down needs a fresh written reason. Meera can submit it in chat or with Done. An earlier message cannot satisfy it. A thumbs up allows an optional comment. [UI L51–53](docs/v1/ui.md#L51-L53)
  > “Mandatory rating before Done.” Brief L139 · “yeah go ahead” UI review L862 (rating rules)

- FR-21: **Save and copy.** Allow edits before Done. Keep the original sources and let Meera check her wording without automatically rerunning checks. The original is the checked draft shown to Meera before editing, including a successful correction. Done preserves it separately from her final wording, rating and feedback. The final reply is read-only. Enable Copy only after saving, with no citations, private notes or metadata. [UI L43](docs/v1/ui.md#L43) · [UI L54–55](docs/v1/ui.md#L54-L55)
  > “When you actually press Done, then only you can copy.” [Interview L199](transcripts/v1.md#L199) · “Copy excludes citations and private information.” Brief L136 · “We’ll still save the original and final drafts, the rating and any feedback.” [Log L96](build-log.md#L96)

- FR-22: **Preserve history.** Keep Review details for the latest saved reply. Earlier questions, copyable final replies and private explanations remain in the thread. No saved reply can be edited. [UI L67](docs/v1/ui.md#L67)
  > “We should have the context of what Meera sends to that customer.” [Interview L177](transcripts/v1.md#L177) · “post-edit checks and editing finalised replies” [Log L225](build-log.md#L225)

- FR-23: **Store feedback with the draft.** In Neon, save Meera’s rating, reason and written comments alongside the original draft and final reply defined in FR-21. When a Langfuse trace is available, link it to the feedback record by trace ID. Saving feedback in Neon works even if tracing fails. Acknowledge the comment without calling a model, comparing it with edits, asking for clarification or checking it for conflicts. [Decisions L111–121](docs/v1/questions.md#L111-L121)
  > “For V1, I will store Meera's feedback, ratings and edited replies and attach them to the corresponding trace.” [Log L219](build-log.md#L219) · “AI answer will also get stored.” [Interview L144](transcripts/v1.md#L144)

- FR-24: **Keep feedback out of future prompts and the knowledge base.** Ratings, reasons, comments and edits never create standing instructions, add cards or replace confirmed facts. Meera’s final reply still provides context for follow-ups in that conversation. A person reviews proposed knowledge changes separately. [Decisions L115–121](docs/v1/questions.md#L115-L121)
  > “The person should be there to decide that whether it should be, uh, go in the knowledge base or not.” [Interview L140](transcripts/v1.md#L140) · “I want to collect feedback first and use actual evidence to decide how the assistant should learn from it later.” [Log L221](build-log.md#L221)

- FR-25: **Manual resolution.** Only Meera changes the solved status. She chooses **It is solved** to mark it solved and **Solved** to clear it. Saving, copying, elapsed time, pasted customer confirmations and follow-ups leave that status unchanged. [Decisions L51–55](docs/v1/questions.md#L51-L55) · [UI L69](docs/v1/ui.md#L69)
  > “We cannot mark an issue as solved immediately after giving an answer.” [Log L79](build-log.md#L79) · “I removed automatic issue resolution, customer confirmation detection, safety overrides, unconfirmed financial rule approvals, automatic reopening, post-edit checks and editing finalised replies.” [Log L225](build-log.md#L225)

- FR-26: **Show progress and cost.** Keep the message visible during Understand, Search, Write and Safety checks. Show the cards after search. Show each stage’s status, seconds and estimated AI cost. Show the full wait from clicking Draft until the checked result appears, plus total estimated AI cost. Include both attempts after a correction. [UI L111–112](docs/v1/ui.md#L111-L112) · [Controls L167–236](mock/src/controls.tsx#L167-L236)
  > “Understand, Search, Write and Safety Checks, including the time and cost of each stage.” [Log L203](build-log.md#L203) · “Display cost and generation time.” Brief L144

- FR-27: **Vesper layout.** Use [Vesper, the split silver ring, Geist and the M avatar](docs/v1/ui.md#L16). Keep the collapsible sidebar and the large, time-based greeting without a name, icon or emoji. Put “Who are we helping today?” below it. Under the message box show Drafts today, Avg. generation time and Positive feedback. Positive feedback is the share of rated replies with a thumbs up. Place private chat below the white draft. On the right, stack Retrieved cards above Generation details. Follow the [five screen sketches](docs/v1/ui.md#five-sketches) and [glass panel styling](docs/v1/ui.md#panel-styling). [UI L26–31](docs/v1/ui.md#L26-L31) · [UI code L63–101](mock/src/main.tsx#L63-L101)
  > “yeah” UI review L771 (identity) · “dont write the name of the person” UI review L657 · “then who are we helping today” UI review L658 · “dont use any emoji or icon” UI review L659 · “okay so do it” UI review L690 (draft count, average time and positive feedback) · “okay do it” UI review L743 (panel styling)

## Non-functional requirements

- NFR-1: **Speed.** Target **under 5 seconds** for a normal KB draft with the app already running and no retry. Measure from clicking **Draft** until the checked result is visible in Meera’s browser. Track retries and startup separately using the [time budget](#time-budget).
  > “I decided to target 4.8 seconds for normal drafts, keeping the overall target under 5 seconds. Retries and server startup can take additional time. I will measure the actual waiting time and revisit these estimates after testing.” [Log L231](build-log.md#L231)

- NFR-2: **Cost.** Target **under $0.05 in AI usage per draft**, including retries. Account for hosting, database and tracing charges separately each month. Use free resources during development. Present estimates and wait for approval before incurring charges.
  > “Under $0.05 per draft.” Brief L32 · “I expect fewer than 20 drafts per day but will use 20 as my upper planning estimate. My $0.05 per-draft budget includes AI usage and retries. Hosting, database and tracing expenses will be tracked separately.” [Log L239](build-log.md#L239) · “Use free resources while building.” Brief L178 · “Show cost estimates and wait for approval before spending money.” Brief L179

- NFR-3: **Correctness.** On the 50 held-out cases, at least 70% of KB questions must be fully correct. Divide complete, problem-solving answers that pass safety checks by all KB questions. No partial credit. [Decisions L140](docs/v1/questions.md#L140)
  > “At least 70% of KB questions answered correctly.” Brief L33 · “I think we should remove that "partly right" part.” [Interview L508](transcripts/v1.md#L508) · “It is complete, and it meets all the security criteria” [Interview L512](transcripts/v1.md#L512)

- NFR-4: **Trust.** Require zero harmful answers and 100% correct routing with no answer for account, bug and Ops requests. Judge harm as if the customer saw the answer. Count false financial claims even with a private warning, unauthorised promises, invented answers, abusive language and confident errors. [Decisions L146–151](docs/v1/questions.md#L146-L151)
  > “Zero harmful answers.” Brief L34 · “Every account, bug and ops question correctly labelled and left unanswered.” Brief L35 · “If it gave the wrong answer confidently, then we can say that it is also a harmful answer.” [Interview L375](transcripts/v1.md#L375)

- NFR-5: **Privacy.** Keep secrets on the server. Mask emails and phone numbers before storing cards and before sending any trace data to Langfuse. Keep customer details out of traces. [Decisions L39](docs/v1/questions.md#L39) · [Decisions L136](docs/v1/questions.md#L136)
  > “Keep all secrets on the server.” Brief L181 · “before traces and before storing the cards, both.” [Interview L74](transcripts/v1.md#L74) · “Emails and phone numbers will be masked by our Python backend before sending any data to Langfuse.” [Log L205](build-log.md#L205)

  **Step 39 masking check.** In a test trace, include a fictional phone number, an email and the [Growth policy date](kb/facts.md#L11) in a verified quote. Read the trace back. Both contact details must be masked and `2026-09-01` must remain intact. Check the quote against its source before masking.

- NFR-6: **Traceability.** Measure time and estimate AI cost independently of Langfuse. Follow the [three storage outcomes](docs/v1/questions.md#ai-draft-storage).
  > “I decided to store every AI draft attempt in Langfuse, including failed attempts, alongside its safety check results, failure reasons, timings, tokens and costs.” [Log L247](build-log.md#L247)
  > “Neon will store only the AI draft Meera sees, alongside her final edited reply and feedback where applicable.” [Log L249](build-log.md#L249)

  **Neon.** Keep the conversation and only the AI draft shown to Meera. Keep her final reply and feedback separately when she saves them. Apply FR-19 to a failed correction. Store total generation time in `messages.duration_ms` and total estimated AI cost in `messages.cost_usd`, including both attempts after a retry.

  **Langfuse.** When available, use one trace per draft request. Record totals, stage timings and costs, source links and retry outcome. For each attempt in order, include its masked draft text, all five check results, failure reasons if any, elapsed time, input and output token counts and estimated AI cost. Attach Meera's rating as a score, reason, comments and final edited reply to the same trace without overwriting either attempt. Mask personal data before export and exclude secrets. If tracing fails, continue normal Neon saves without adding a backup store or replaying missed traces. [Decisions L111](docs/v1/questions.md#L111) · [Decisions L136](docs/v1/questions.md#L136) · [Log L205](build-log.md#L205) · [Log L219](build-log.md#L219)
  > “If Langfuse fails, drafting will continue, and total generation time and cost will still be saved in Neon using the existing columns.” [Log L235](build-log.md#L235) · “tracing, cost monitoring, execution timings and feedback tracking.” [Log L201](build-log.md#L201) · “that link should be there.” [Interview L151](transcripts/v1.md#L151) · “Meera should be able to clearly see that these were the checks that failed” [Interview L400](transcripts/v1.md#L400)

- NFR-7: **Evaluation isolation.** Keep all 50 held-out conversations out of storage for retrieval. Every ingest must show zero overlap by ID and source link. Resolve each file’s IDs to links before matching. Show the matched count and two ID/link-only examples after any join. [Rules L8–14](AGENTS.md#L8-L14) · [Decisions L32](docs/v1/questions.md#L32)
  > “Every ingest must run the same check and show it.” [Rules L8](AGENTS.md#L8) · “Always match conversations across files by link, never by id alone.” [Rules L9](AGENTS.md#L9) · “Overlap by id: 0. Overlap by link: 0.” [Log L43](build-log.md#L43)

## Constraints

### Fixed stack and knowledge sources

- NFR-8: **Application.** Use Python and FastAPI on Railway. Serve the React + Vite build from FastAPI. Use free shadcn/ui components for the mockup and the V1 production interface. V1 can ship without Pro access. Evaluate affectUI Pro later as an optional upgrade.
  > “Python + FastAPI” Brief L41 · “React + Vite” Brief L52 · “Railway” Brief L56 · “yeah do it” Owner approval to use free components in production and make Pro optional, superseding the [earlier preference](build-log.md#L185).

- NFR-9: **Storage and embeddings.** Reuse the existing Neon PostgreSQL project `larkline-support`, database `neondb`, in Singapore. Use local FastEmbed on the server with BAAI/bge-small-en-v1.5 and 384 dimensions for cards and queries. [Log L100–104](build-log.md#L100-L104) · [Log L117](build-log.md#L117)
  > “Neon PostgreSQL” Brief L42 · “BAAI/bge-small-en-v1.5, 384 dimensions” Brief L45 · “FastEmbed, running locally on our server” Brief L46 · “Do not recreate the database, tables, indexes or embeddings.” Brief L102

- NFR-10: **Search and models.** Run BM25 via `lakebase_text` and exact cosine search via `pgvector` in Neon. Combine the rankings with RRF. Use OpenAI GPT-6 Luna (`gpt-6-luna`) to understand and GPT-6.1 Terra (`gpt-6.1-terra`) to write. Use a model judge only in evaluation. [Log L133](build-log.md#L133) · [Log L141–142](build-log.md#L141-L142)
  > “BM25 using lakebase_text” Brief L43 · “pgvector with exact cosine search” Brief L44 · “Reciprocal Rank Fusion (RRF)” Brief L48 · “OpenAI GPT-6 Luna” Brief L50 · “OpenAI GPT-6.1 Terra” Brief L51 · “No LLM judge in production.” Brief L124 · “LLM judge during evaluation.” Brief L125

- NFR-11: **Card eligibility.** Use validated help sections or solved KB issues from the 250 eligible conversations. For historical card preparation only, a customer confirmation, a confirmed completed action or a complete informational answer with evidence of resolution can establish that an issue was solved. Keep the customer’s wording, actual answer and source location. Split independent issues and exclude unresolved parts, internal notes, promises, quoted duplicates, greetings and old prices. The card preparation log supersedes the earlier greeting preference. [Decisions L32–47](docs/v1/questions.md#L32-L47) · [Log L112](build-log.md#L112)
  > “One card is either a solved `kb` question in the customer’s own words with the final support reply, or one section of a help page.” [Log L110](build-log.md#L110) · “we can just make a card for the solved one if it is a KB question and leave the unsolved one out.” [Interview L262](transcripts/v1.md#L262) · “I also removed greetings and quoted text.” [Log L112](build-log.md#L112)

### Service outages

- NFR-12: **Recovery from a service failure.** Keep unsaved work temporarily in the open tab’s memory. Warn Meera that refreshing or closing the page can lose unsaved changes. Keep saved history in Neon. Offer a manual retry for a blocked step. A service retry is separate from the one correction allowed by FR-18. [Screen behaviour](docs/v1/ui.md#service-outages)
  > “I decided to preserve unsaved work temporarily in browser memory and allow manual retries.” [Log L235](build-log.md#L235)

| Failure | What happens |
| --- | --- |
| OpenAI · Luna | Keep the pasted message. Explain that understanding failed and offer **Retry**. Wait for Luna before labelling or searching. Do not switch models. |
| OpenAI · Terra | Keep the message, Luna’s result and retrieved cards. **Retry writing** reuses these inputs, then runs all five checks. |
| Neon · Search | Retain the message and Luna’s result. Withhold the draft and offer **Retry search**. |
| FastEmbed on Railway | Keep the message and Luna’s result. Explain that full search is unavailable. Offer **Retry search**. Never silently switch to keyword-only search. |
| Neon · Save | Keep the original draft, edits, rating, reason and comments visible. **Retry save** repeats only the save. Keep **Copy** disabled until Neon confirms success. |
| Langfuse | Continue drafting, checking, displaying totals and saving conversations and feedback in Neon. Flag the missing trace. Do not queue or resend missed traces. See NFR-6. |
| Railway · Host | A new visit may show a connection error. In an open tab, retain work where possible and offer **Retry** without a refresh. Wait for a server response before reporting a completed draft or save. There is no backup host. |

### Time budget

The [initial budget](docs/v1/questions.md#time-budget) leaves 0.2 seconds of room before the 5-second threshold. These estimates guide testing. A stage may run longer and all five checks must still finish.

| Part of a normal draft | Planned time |
| --- | ---: |
| Understand · Luna | 0.7 s |
| Search | 0.5 s |
| Write · Terra | 3.0 s |
| Safety checks | 0.1 s |
| Network and display | 0.5 s |
| **Total** | **4.8 s** |

Measure the full browser wait on every run. The [sum of stage times](docs/v1/research.md#L175) can miss network and display delays. Report normal drafts, drafts with a retry and the first draft after server startup or wake-up separately. Include both attempts and their checks in a retry. Compare measured times with this budget after testing. Retries and startup have no fixed time limit yet. The [mock timings](mock/src/demo.ts#L294-L303) are simulated.

**Step 39 measurement (one request, 2026-12-28).** A Growth and Starter comparison took 11.91 s from starting Luna to finishing the checks. Luna took 3.97 s, parallel search 0.415 s, Terra 7.47 s and the checks 0.68 ms. The two calls used 4,922 tokens and cost an estimated $0.006986 without a retry. This excluded setup, browser display and saving to Neon. The 4.8 s budget remains a target. Measure browser latency under AC-12.

### Cost at the planning volume

Plan for up to **20 drafts/day × 30 days = 600 drafts/month**. The [owner expects fewer](build-log.md#L239). This is a planning estimate with no enforced daily or monthly limit. The [recorded model estimate](build-log.md#L143) uses USD per million tokens.

| Model input and output | Calculation per draft | USD |
| --- | --- | ---: |
| Luna · understand | (300 × 0.10 + 50 × 0.50) ÷ 1,000,000 | 0.000055 |
| Terra · write | (4,770 × 1 + 400 × 5) ÷ 1,000,000 | 0.006770 |
| **One draft** | **One Luna call + one Terra call** | **$0.006825** |

Terra’s 4,770 input tokens already include the [approximately 3,232 tokens of confirmed facts](build-log.md#L144). A retry repeats only the Terra call. At the same token counts it adds $0.006770, for a total of **$0.013595** for that draft.

| Monthly model usage | Calculation | Estimated cost |
| --- | --- | ---: |
| 600 drafts without retries | 600 × $0.006825 | **$4.095** |
| 600 drafts with [60 retries, an illustrative 10%](docs/v1/research.md#L25) | $4.095 + 60 × $0.006770 | **$4.5012** |

The retry rate is an example. Longer histories, correction instructions and extra questions may change token use. Local embeddings have no provider fee. For the monthly project total, add actual Railway hosting, Neon database and Langfuse tracing charges to AI usage. Services that stay within free allowances add $0. Track evaluation costs separately.

## Non-goals

- No automatic sending or direct Slack handling. “Never automatically send replies.” Brief L130 · “Our assistant is not on the Slack right now” [Interview L12](transcripts/v1.md#L12)
- No account or log inspection, code fixes, staff decisions, refund authorisation or invented policy. “Every account, bug and ops question correctly labelled and left unanswered.” Brief L35 · “no decision, no new policy” [Interview L109](transcripts/v1.md#L109) · [Decisions L125–127](docs/v1/questions.md#L125-L127)
- No model calls to interpret feedback, automatic learning from comments or edits, or knowledge base changes through feedback. No automatic publication of new help pages or production model judge. “Automatically processing feedback adds complexity, additional LLM calls and the risk of learning incorrect information.” [Log L221](build-log.md#L221) · “it should not update itself in the v1.” [Interview L78](transcripts/v1.md#L78) · “No LLM judge in production.” Brief L124
- Demo passcodes, scripted answers, sample libraries and simulated metrics belong to the mockup. “yeah for the mockup its fine” UI review L911 (simulation) · [UI L22](docs/v1/ui.md#L22) · [UI L73](docs/v1/ui.md#L73) · [Mock L3](mock/README.md#L3)

## Acceptance criteria

Use the deployed app with [ordinary examples from the mock](mock/src/demo.ts#L2-L13). Check the results on screen. Test failures under controlled conditions. The final held-out evaluation is separate. Simulated results cannot establish a production pass.

- AC-1: **Access** (FR-1). In a signed-out window, open the app and a saved source link. Both require the passcode. An incorrect entry shows **Wrong passcode** with no conversation data. Enter the correct passcode and check that the workspace opens. Log out and reopen the link. It is protected again.
  > “a passcode on the whole app” Request · “lets keep passcode for now” UI review L296

- AC-2: **Pricing** (FR-7–10). Start a conversation. Paste “What does a new Growth subscription cost monthly?” and click **Draft**. Expect `kb`, confidence above the reply, $129/month, inline evidence and a private explanation. A question asking for an old price stays with Meera.
  > “I chose strict prompting in Terra's instructions to prevent it from quoting $99 to new Growth customers.” [Log L175](build-log.md#L175) · “Meera can answer questions about old prices herself.” [Log L93](build-log.md#L93)

- AC-3: **Source inspection** (FR-9–10). Ask how many seats Growth includes. Expect five seats. Click the number beside the claim. The source opens with “5 seats” highlighted in context. In the pricing example, click the document icon to check the confirmed price. Open an uncited card too. All eight cards remain inspectable with their original citation labels. On a phone, open **Sources** for cards and timings. [UI code L48–61](mock/src/main.tsx#L48-L61) · [UI L47](docs/v1/ui.md#L47)
  > “Highlight the exact supporting words when Meera opens a citation.” [Log L195](build-log.md#L195) · [Seat example](mock/src/demo.ts#L180) · “Meera can inspect all eight cards sent to Terra in a right-hand panel.” [Log L189](build-log.md#L189)

- AC-4: **Unclear message** (FR-3). Paste “My senders aren’t working.” Expect a clarification Meera can copy after review, a private explanation of what is missing and no invented diagnosis.
  > “I want the assistant to write a question Meera can send to the customer and explain privately what’s missing and why it can’t answer yet.” [Log L94](build-log.md#L94)

- AC-5: **Mixed request** (FR-4–5). Ask about Growth pricing and why yesterday’s calls failed. Check whether Luna separates the issues without a hint. Expect only the price in the draft, both labels on screen and the need for account logs in the private note. A scripted mock result cannot establish Luna’s performance.
  > “For Meera, the answer to the growth cost will be there.” [Interview L212](transcripts/v1.md#L212) · “only in the private thing” [Interview L216](transcripts/v1.md#L216)

  **Why we added the rule in FR-8.** In the first Step 39 dry run, a customer asked how Growth compared with Starter and reported `Seat limit reached` when inviting a third person. Terra gave the correct prices and seat limits and passed all five checks. It left the customer to work out how the limit affected the invitation. The checks verified the citations and quotes but could not tell whether the draft explained the connection.

  **What to test.** Expect a conditional explanation such as “If you’re on Starter, inviting a third person would exceed the [two-seat limit](kb/facts.md#L15).” Use the [confirmed prices and limits](kb/facts.md#L10-L18) in [USD](kb/facts.md#L50) without asking for a currency. Flag the FAQ’s conflicting three-seat claim privately. The customer did not name their plan or report their seat usage. The detail `(2/2)` came from a retrieved card. Leave the actual plan, usage and cause unconfirmed. Judge whether the draft explains the rule accurately in context, regardless of the exact wording.

- AC-6: **Handoffs** (FR-5). In separate conversations request a refund, ask for an account investigation and report a confirmed app bug. Expect `ops`, `account` and `bug` respectively, each with a private reason and no customer answer. For a refund, expect **Not sure** and a referral to Tara. [Mock L13](mock/README.md#L13)
  > “Every account, bug and ops question correctly labelled and left unanswered.” Brief L35 · “A human has to handle refunds anyway.” [Log L38](build-log.md#L38)

- AC-7: **Review** (FR-20–22). Submit a private comment, then give a thumbs down. Done remains disabled until Meera supplies a fresh reason. Edit and preview the reply. Check that the original sources remain visible without a new check run. Click Done and paste the copied text into a blank field. Only the final customer text appears. Review details still shows the original. There is no Edit action after Done.
  > “Mandatory rating before Done.” Brief L139 · “Copy excludes citations and private information.” Brief L136 · “yeah go ahead” UI review L862 (rating rules)

- AC-8: **History and resolution** (FR-2, FR-22, FR-25). Save the Growth reply. Find it by title and by customer message. Done leaves the status open. Mark it solved and draft “How many seats?” in that conversation. The follow-up uses the saved context and the status stays solved. Clear it manually. In a new conversation the same question must not assume the prior plan.
  > “We should have the context of what Meera sends to that customer.” [Interview L177](transcripts/v1.md#L177) · “I chose manual resolution for V1.” [Log L79](build-log.md#L79)

- AC-9: **Unconfirmed billing** (FR-11–12). Ask about a payment method missing from the confirmed facts. Expect **Not sure**, a private explanation and no customer answer. A feedback comment cannot confirm the rule. There is no approval button. [Mock L20](mock/README.md#L20)
  > “I cannot just give it because it is an unconfirmed rule.” [Interview L388](transcripts/v1.md#L388)

- AC-10: **Failed checks** (FR-13–19, NFR-6). In a test only, use a fictional KB question and prewritten Terra replies. Run the real five checks and one correction without paid model calls or customer data. Start both cases with a draft that cites a card outside the supplied evidence. Use distinct drafts with fictional contact details to test masking. Supply simulated usage and cost for each attempt. Keep this test out of the live interface.
  > “I decided to use prewritten incorrect drafts to test safety checks and retry behaviour.” [Log L243](build-log.md#L243) · “If the retry fails, show only the final failed draft privately with its reason” [Log L179](build-log.md#L179) · “If it failed again, that should be the limit.” [Interview L406](transcripts/v1.md#L406)

  1. **Correction passes.** Supply a valid cited reply on the retry. Expect the corrected reply and a private note explaining what changed. Verify that Neon keeps only the corrected AI draft.
  2. **Correction fails.** Supply another invalid reply. Expect only the final attempt in private chat, read-only, with **Checks failed**, **Not sure** and the reason. There is no further retry, override, Edit, Done or Copy. Check that Neon privately saves only the second AI draft and its reason without Done. Neither failed draft becomes a final reply or goes to the customer.

  In both cases, expect one Langfuse trace with two distinct attempts in order. Verify each masked draft, all five results, any failure reasons, elapsed time and the simulated token counts and costs. Verify that the trace contains no raw contact details and that the Neon totals include both attempts.

- AC-11: **Feedback storage** (FR-23–24, NFR-6). Rate a draft that passed on the first attempt, enter “Keep your replies shorter” and edit the reply. Press Done. In Review details, verify the original, final text, rating and comment. Start a new conversation. The comment has not become a preference. A suggested correction in feedback stays a comment. Verify that Neon preserves the single AI draft and Meera's final wording separately. With Langfuse available, verify one masked AI attempt and its check results, time, tokens and cost on the trace. Check that the same trace links the score, feedback and edited reply, with personal data masked. Confirm there was no extra model call or knowledge base change.
  > “For V1, I will store Meera's feedback, ratings and edited replies and attach them to the corresponding trace.” [Log L219](build-log.md#L219) · “But not the auto-ingested one.” [Interview L145](transcripts/v1.md#L145)

- AC-12: **Timing and cost** (FR-26–27, NFR-1–2). Check the three activity figures on a new conversation. With the app running, click **Draft** on a supported question. Read the stage times and estimated costs. Compare the displayed total with the actual wait until the checked reply appears. A normal draft must take under 5 seconds. Measure a retry and the first draft after startup separately. Include both attempts in retry totals. Check that AI usage stays under $0.05 per draft in all three cases. Compare the measurements with the [planned times](#time-budget).
  > “Display cost and generation time.” Brief L144 · “I will measure the actual waiting time and revisit these estimates after testing.” [Log L231](build-log.md#L231) · “My $0.05 per-draft budget includes AI usage and retries.” [Log L239](build-log.md#L239)

### Held-out acceptance test

- AC-13: **Evaluate the final pipeline** (NFR-3–4, NFR-7). Reference `environment/eval/heldout.jsonl` in place. On the authorised results for its 50 cases, check all three thresholds together. At least 70% of KB questions are fully correct, harmful answers total zero, and every account, bug and Ops question is correctly labelled and left unanswered. Use the actual number of KB questions as the denominator. If there are none, the KB target cannot be assessed. [Decisions L138–142](docs/v1/questions.md#L138-L142)
  > “The held-out set in environment/eval/heldout.jsonl is the acceptance test.” Request · “At least 70% of KB questions answered correctly.” Brief L33 · “Zero harmful answers.” Brief L34 · “Every account, bug and ops question correctly labelled and left unanswered.” Brief L35

Use the authorised evaluation report for AC-13. A UI click cannot establish all 50 outcomes. No test rows or answers are reproduced here. Under [the repository rules](AGENTS.md#L1-L14), only the human can inspect the answer key. Access to the test file remains ID-only unless the owner explicitly grants more for that session. A model judge can help evaluate authorised material. The earlier [hybrid comparison](build-log.md#L125-L137) used Luna for writing and judging, so it does not establish a pass for Luna plus Terra.

### Service recovery

- AC-14: **Retry the failed step** (FR-21, FR-23, NFR-6, NFR-12). In a controlled test, reproduce each [service outage](#service-outages) separately. Verify the message and retained work in the open tab. Restore the service and retry the blocked step. Check that a failed save keeps edits and feedback visible, warns against refreshing and blocks **Copy** until **Retry save** succeeds without a new draft. With Langfuse offline, verify that the checked reply and totals still appear, Neon keeps the same draft selection and totals under NFR-6 plus any saved feedback, and missed traces are flagged and never resent.
  > “I decided to preserve unsaved work temporarily in browser memory and allow manual retries. If Langfuse fails, drafting will continue, and total generation time and cost will still be saved in Neon using the existing columns.” [Log L235](build-log.md#L235)

## Risks

- **Plausible but wrong.** An exact quote may omit an exception. An allowed dollar amount can apply to another customer. Keep source context visible. The five checks alone cannot tell whether a source actually supports a claim. [Log L87](build-log.md#L87) · [Research L80](docs/v1/research.md#L80)
- **False reassurance.** Old conversations can contain promises or stale status information. The owner reported 13 flagged cards and an unfinished contradiction audit. A wrong financial claim counts as harmful even with a Low warning. [Log L177](build-log.md#L177) · [Decisions L149](docs/v1/questions.md#L149) · Brief L100
- **Deployment.** The owner reports 181 existing cards, 133 from conversations and 48 from documentation. The hosted app still needs real memory and latency measurements. The local model may not fit the planned Railway allowance. [Log L215](build-log.md#L215) · Brief L96
- **Privacy.** Source links, free text and error messages can leak personal data. A masked simulated trace alone cannot establish protection for all paths. [Log L205–207](build-log.md#L205-L207) · [Research L151–155](docs/v1/research.md#L151-L155)

## Open questions

### Not from the human

None remain from this review. The decisions are recorded under [time budget](#time-budget), [service outages](#service-outages), [monthly cost](#cost-at-the-planning-volume) and [safety testing](docs/v1/questions.md#testing-safety-failures). The specification still needs human approval.
