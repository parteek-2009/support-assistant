- Never open, read, list or search anything inside environment/answers/. Not even its
  file names. It is the answer key, and only the human opens it.
- From environment/eval/heldout.jsonl you may read only the "id" field, unless the human
  says otherwise in that session. It is the exam paper.
- Never print, log or commit a secret. Keys live in .env, which is never committed.
- Never create accounts, never type passwords or keys. The human does that.
- Do not build anything that is not in an approved Genesis task.
- Nothing from docs/v0/heldout-ids.txt may ever be stored in the knowledge base. Every ingest must run the same check and show it.
- Always match conversations across files by link, never by id alone. If a file has no link,
  first get the link using its id: docs/v0/rungs.jsonl uses the ids in
  docs/v0/conversations.jsonl; docs/v0/heldout-ids.txt uses the ids in
  environment/conversations.jsonl. When matching, read only the id and link fields from
  environment/conversations.jsonl. After any join, show the matched count and 2 examples,
  with ids and links only.
