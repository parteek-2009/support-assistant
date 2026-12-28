# Vesper · Larkline support prototype

Run `npm run dev` from `mock/`. On a fresh checkout, run `npm ci` in that folder first. Open the local URL Vite prints. Click **Autofill**, then **Login**. Only use sample data. The login is simulated and provides no access control.

## Try the workflow

Choose **Try an example** below the message box, select a message and click **Draft**. You can also paste a message and press Ctrl+Enter or ⌘+Enter.

| Example | What to look for |
| --- | --- |
| Growth pricing | The $129 monthly price, inline card and fact citations, eight retrieved cards, and the time and cost breakdown. |
| Sender issue | A clarification question and a private explanation. |
| Refund request | An Ops handoff with **Not sure** confidence and no customer draft. |
| Two questions | Only the pricing question gets an answer. The account issue stays private. |
| Checks failed | Only the failed retry is shown privately, marked **Checks failed** and **Not sure**. There is no Edit, Done, Copy or override action for it. |
| Corrected reply | The private note explains the correction on the retry. |
| Search interrupted | Retry without pasting the question again. |
| Save interrupted | Edit and rate the reply. The first save fails. Retry with the same text and rating. |
| Conflicting sources | The example has a Medium label and a private note about the conflicting evidence. No source-count formula is used. |
| Unconfirmed billing rule | Expect **Not sure**, a private explanation and no customer draft or confirmation button. |

For a complete review, open a citation, edit a draft, try thumbs down, and give a reason in private chat. Choose **Done** and then **Copy**. Paste into an empty field to check that only the customer reply was copied. Open **Review details** to compare the original with the final wording. Try a follow-up such as “How many seats?” after saving a Growth reply.

## Design assumptions to review

1. **Identity.** I used Vesper from the sketch as the workspace name, a split silver ring as the mark and Meera’s initial for her avatar. The typeface is Geist.
2. **Demo access.** Any four digits work. Autofill generates disposable digits. An empty or incomplete entry shows the error. Refreshing or logging out clears the session.
3. **Navigation.** The rail opens Home, search, the sample library and examples. The bottom icon logs out. Search matches conversation titles and customer messages. The greeting follows the browser’s clock.
4. **Conversations.** Five samples open directly in review. Search by title or message. New conversations take their title from the selected example or first message. Only Meera changes the solved status using **It is solved** or **Solved**.
5. **Evidence.** Numbered citations open sample excerpts in a dialog. A document icon opens the confirmed price excerpt. Card labels refer to the assistant’s original draft. After edits, the original sources stay available for manual review and the new wording is unverified.
6. **Mobile.** A menu opens the sidebar. At widths of 1,100 pixels or less, **Sources** opens the cards and stage timings together.
7. **Feedback.** Rate before Done. A thumbs down requires a new reason, submitted in chat or saved with Done. A thumbs up allows an optional comment.
8. **Private chat.** Feedback gets a simple acknowledgement and stays with this message for the session. It never changes future replies or the knowledge base. Failed retries appear here as private, read-only text.
9. **History.** Edit and preview before Done. Final replies are read-only and copyable. Review details shows the original draft and feedback for the latest saved reply. Older turns keep the question and the final reply or a private explanation.
10. **Simulation.** The sample scenarios, stage durations, costs and failure paths are fixtures. A few keywords and the previous reply control follow-ups. The mock has no live search, AI, backend, durable storage or sending. No message is sent by Done or Copy.

The screens follow the [five sketches and theme references](../docs/v1/ui.md). The [review rules](../docs/v1/questions.md#ui) describe the intended product behaviour.

## Check feedback storage

In **Growth pricing**, rate the reply and enter “Keep your replies shorter.” Submit the comment in private chat, then press **Done**. Open **Review details** and check that the comment appears once. Start a new conversation with the same example. The full sample reply still includes seats and credits. Repeat the check by typing the comment and pressing **Done** directly.

The mockup uses session memory only. The deployed app will link feedback to the original Langfuse trace after masking personal data.

## Check the simplified flow

- Mark a saved conversation solved and draft a follow-up. Its status stays solved until you manually clear it. Search for an earlier message to find the conversation again.
- Try **Two questions**. The example is scripted. Test how well Luna splits independent issues separately when the live pipeline is available.
- Try **Checks failed** and **Unconfirmed billing rule**. Both allow a follow-up message. Neither offers a reply to copy.
