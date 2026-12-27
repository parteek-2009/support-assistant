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
| Checks failed | Compare both private attempts. Select one, give a rating and record a reason before approving an override. |
| Corrected reply | The private note explains the correction on the retry. |
| Search interrupted | Retry without pasting the question again. |
| Save interrupted | Edit and rate the reply. The first save fails. Retry with the same text and rating. |
| Conflicting sources | Compare cards 1 and 8 to see why confidence is Medium. |
| Unconfirmed billing rule | The financial answer stays blank until Meera confirms the fictional rule for this reply. |

For a complete review, open a citation, edit a draft, try thumbs down, and give a reason in private chat. Choose **Done** and then **Copy**. Paste into an empty field to check that only the customer reply was copied. Open **Review details** to compare the original with the final wording. Try a follow-up such as “How many seats?” after saving a Growth reply.

## Design assumptions to review

1. **Identity.** I used Vesper from the sketch as the workspace name, a split silver ring as the mark and Meera’s initial for her avatar. The typeface is Geist.
2. **Demo access.** Any four digits work. Autofill generates disposable digits. An empty or incomplete entry shows the error. Refreshing or logging out clears the session.
3. **Navigation.** The rail opens Home, search, the sample library and examples. The bottom icon logs out. Search matches conversation titles and customer messages. The greeting follows the browser’s clock.
4. **Conversations.** Five samples open directly in review. A new thread gets its title from the selected example or the first message. Drafting a follow-up reopens a solved conversation.
5. **Evidence.** Numbered citations open sample excerpts in a dialog. A document icon opens the confirmed price excerpt. Card labels refer to the assistant’s original draft. After edits, the original sources stay available for manual review and the new wording is unverified.
6. **Mobile.** A menu opens the sidebar. At widths of 1,100 pixels or less, **Sources** opens the cards and stage timings together.
7. **Feedback.** A comment entered after thumbs down can be submitted in chat or saved with Done. An earlier chat message cannot satisfy that requirement. An override always needs its own reason. Reopening a saved reply retains its rating.
8. **Private chat.** Replies are scripted. Asking for shorter replies trims the extra plan details in subsequent sample pricing replies. Asking for more detail restores them. Billing confirmation applies to the current reply only.
9. **History.** Edit and detailed review are available for the latest reply. Earlier turns keep the question and the final copyable reply or a private handoff note.
10. **Simulation.** The sample scenarios, stage durations, costs and failure paths are fixtures. A few keywords and the previous reply control follow-ups. The mock has no live search, AI, backend, durable storage or sending. No message is sent by Done or Copy.

The screens follow the [five sketches and theme references](../docs/v1/ui.md). The [review rules](../docs/v1/questions.md#ui) describe the intended product behaviour.
