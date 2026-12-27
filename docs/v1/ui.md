# Larkline Support Assistant · V1

## Meera’s workflow

1. **Sign in.** Meera enters her passcode and sees an error if it’s incorrect.
2. **Paste.** Meera starts a conversation or opens an existing one, checks the history and pastes the customer’s message.
3. **Draft.** Meera clicks **Draft**, follows the progress and checks the reply against its sources. If the assistant can’t answer, she sees why in private.
4. **Feedback.** Meera edits and rates the reply, adds feedback in private chat and clicks **Done** to save the final text and reveal **Copy**.

## Confirmed design decisions

These ten decisions describe the [clickable mockup](../../mock/README.md). Where the planned V1 product differs, the distinction is called out below. Meera always sends the customer reply herself.

### 1. Identity

The workspace is **Vesper**. Use the split silver ring as its logo and **Geist** for the typeface. Show Meera’s name and her **M** avatar at the bottom of the conversation sidebar.

### 2. Passcode access

Use a single passcode field and a **Login** button. Omit the email field in the original sketch. An empty, incomplete or invalid entry shows **Wrong passcode** below the field.

**Mockup only.** Any four digits work. **Autofill** generates temporary digits. Refreshing the page or logging out resets the session, including conversations, edits and feedback. V1 will require a real passcode.

### 3. Navigation and welcome screen

- The full-height navigation rail contains **Home**, **Search conversations**, **Sample knowledge base** and **Try an example**. Place **Log out** below a subtle divider at the bottom. The sample library and examples are demo tools.
- The collapsible sidebar contains search, **New conversation** and **Recent**. Search matches conversation titles and customer messages.
- Use the browser’s local time for a large **Good morning**, **Good afternoon** or **Good evening** heading. Leave out the name, icons and emojis. Underneath, show **Who are we helping today?**
- Place the message box below the greeting, with **Try an example** and **Draft** inside it. Below the box, show **Drafts today**, **Avg. generation time** and **Positive feedback**. Positive feedback is the percentage of rated drafts that received a thumbs up.

The mockup starts with 24 drafts, an average of 3.8 seconds and 92% positive feedback. These simulated figures update as Meera generates and rates drafts.

### 4. Conversations

The five sample conversations open directly in review. A new conversation takes its title from the selected example or the customer’s first message. Each conversation keeps its own history. Generating a follow-up draft in a solved conversation reopens it.

### 5. Citations and evidence

Place every clickable citation beside the sentence it supports. If two sources support one sentence, show both. A numbered citation opens the corresponding card excerpt in a dialog. The document icon opens the confirmed fact excerpt.

For a knowledge base answer, show all eight cards supplied to the writer. **Cited** and **Not cited** describe which cards the original draft linked to. Meera can inspect any card.

**After an edit in the mockup**, keep the original sources available and show “Edited · Check the original sources against your changes.” The mockup doesn’t verify the new wording. **Whether V1 automatically rechecks edited replies remains undecided.**

### 6. Smaller screens

At **1,100 pixels wide or less**, replace the right panel with a **Sources** button that opens the cards and generation details together. On mobile, a menu opens the navigation rail and conversation sidebar.

### 7. Rating and finalising a reply

- Meera edits the draft in place. Keep **Done** disabled until she gives a thumbs up or down and supplies any required reasons.
- **Thumbs up** allows an optional comment. **Thumbs down** prompts “What needs changing?” in private chat. Meera must enter a reason after rating. She can submit it in chat or type it and press **Done** directly. Earlier chat messages don’t count.
- An override always needs its own recorded reason, even after an edit or a thumbs up. A rating comment cannot replace it.
- **Done** saves the final reply and reveals **Copy**. Keep the original draft, rating and feedback for review. **Copy** includes only the final customer text. Exclude citation markers, source links, private notes, feedback and generation details.
- **Edit** reopens the latest final reply and retains its rating. Meera presses **Done** again to save her changes.

### 8. Private chat

Use the same screen for the draft and private chat. Keep confidence explanations, warnings, unanswered questions, conflicting evidence, requests for confirmation and feedback in private chat.

**Mockup only.** Chat responses are scripted. Asking for shorter replies removes extra plan details from subsequent sample pricing replies for this session. Asking for more detail restores them. **Confirm for this reply only** applies a billing rule to the current answer and leaves the knowledge base unchanged.

**Planned V1.** A small edit alone does not teach the assistant a new rule. Clear, non-conflicting [behavioural feedback](questions.md#trust-and-feedback) applies immediately across future conversations. After Meera confirms an [unverified financial rule](questions.md#when-a-financial-rule-is-unconfirmed), ask whether it is a one-time exception or a permanent addition. Only explicit approval makes it permanent.

### 9. Conversation history

Only the latest reply has **Edit** and **Review details**. Earlier turns retain the timestamped customer question and the final, copyable reply. When a question was left unanswered, keep the private explanation visible to Meera in the history. Use her final wording as context for follow-ups.

**It is solved** sits beside the conversation title. Marking a reply **Done** or copying it does not mark the issue solved.

### 10. Simulation

The mockup uses sample messages, scripted responses, simulated timings, costs and failure cases. It uses keywords and the previous reply to select follow-ups. There is no live search, AI call, backend, database or permanent storage. Neither **Done** nor **Copy** sends a message.

Use the [sample scenarios](../../mock/README.md#try-the-workflow) to try a vague sender question, a cited $129 Growth reply, a refund request for Ops, a mixed request and the error states below.

## Visual references

The original images show the starting point. The approved styling below takes precedence where the design has changed.

| [Login](theme-login.png) | [Conversation workspace](theme-workspace.png) |
| --- | --- |
| [![Dark login card with silver circuit lines](theme-login.png)](theme-login.png) | [![Light workspace with a dark navigation rail and conversation sidebar](theme-workspace.png)](theme-workspace.png) |
| Centre a dark card on a matte black background. Keep the faint circuit lines, **Welcome Back** heading, one passcode field and silver gradient **Login** button. | Transition gently into the light silver-grey workspace. Use rounded panels, soft shadows, dark action buttons and high-contrast text. Add a diffused lavender-blue glow behind the greeting and message box. |

### Panel styling

- **Navigation.** Align the rail and sidebar at both ends. Use dark smoked glass with thin silver edges, soft highlights and a slightly darker rail. Give **New conversation** a glass finish. Highlight the selected conversation in muted indigo.
- **Conversation.** Tint the customer’s message lavender-grey. Keep the editable draft white with a soft shadow. Use a light blue-grey background (`#F0F3F8`), a subtle border, a slate-blue lock and heading, and a white input for **Private chat**. The lock and heading are enough. Omit the extra privacy caption.
- **Retrieved cards.** Group the cards in one frosted silver-blue panel. Separate uncited rows with fine dividers. Use a light indigo tint and indigo number badges for cited cards, matching the inline citations.
- **Generation details.** Use a dark smoked-glass panel with subtle blue reflections. Give both right-hand panels the same width, corner radius and shadow depth, a soft gradient behind them and an **18px gap**. Show each stage’s icon, time and cost. The coloured bars animate to show each stage’s share of total time. Emphasise the total time and cost. Label demo figures **Simulated**.

### Status colours

Use text or symbols alongside colour. Leave the rest of the interface mostly neutral.

| Element | Treatment |
| --- | --- |
| Draft progress | Light grey for waiting, soft indigo for the running bar and spinner, sage green for completed bars and ticks, muted red for failures. Keep the shimmer subtle and respect reduced motion. |
| Confidence | Green for **High**, amber for **Medium**, orange for **Low** and dusty red for **Not sure**. Keep confidence and question labels outside the reply. |
| Rating | Neutral until selected. Use muted green for thumbs up and muted red for thumbs down. |

## Five sketches

The fourth sketch combines review and feedback. The fifth shows the same conversation after **Done**. Open any photo to see the full drawing.

| Original sketch | What Meera sees |
| --- | --- |
| [![Login with a centred sign-in panel](01-login.jpeg)](01-login.jpeg) | **1. Login**<br>Meera enters her passcode and clicks **Login**. If it fails, show **Wrong passcode** directly under the field and keep the conversation list hidden. |
| [![New conversation with a sidebar and message box](02-new-conversation.jpeg)](02-new-conversation.jpeg) | **2. New conversation**<br>The collapsible sidebar holds search, **New Conversation** and recent conversations. A new conversation opens with a greeting and an empty message box. Returning to a conversation shows its earlier messages above the box. |
| [![Four progress bars with retrieved cards on the right](03-generating-draft.jpeg)](03-generating-draft.jpeg) | **3. Generating the draft**<br>Keep the customer’s message visible above **Understand**, **Search**, **Write** and **Safety checks**. Show a spinner for the active stage, then a tick and elapsed seconds as each stage finishes. Show the cards on the right as soon as search finishes. |
| [![Editable reply above private chat with cards and timings on the right](04-draft-and-feedback.jpeg)](04-draft-and-feedback.jpeg) | **4. Draft and feedback**<br>Each inline citation opens the exact card or confirmed fact supporting that sentence. Mark each of the eight cards **Cited** or **Not cited** once the reply is ready. Keep the label and **High**, **Medium** or **Low** confidence outside the editable reply. Show the draft’s total time and cost under the stage breakdown on the right. |
| [![Saved reply with Edit and Copy above the follow-up box](05-after-done.jpeg)](05-after-done.jpeg) | **5. After Done**<br>Show the timestamped question and final reply with **Edit** and **Copy**. Copy includes only the customer-facing text. Meera sends it herself. **Edit** reopens the reply for another **Done**. The next message uses the saved reply as context. Place **It is solved** beside the conversation title so Meera can confirm resolution separately. |

## Review and feedback on the same screen

| When | What changes |
| --- | --- |
| The question is unclear | Put a clarification question in the reply box. Explain what’s missing in the private note below it. |
| A question needs account access, a bug fix or a staff decision | Label it `account`, `bug` or `ops`. Leave that question unanswered and explain privately why it needs a person. For a mixed message, draft only the supported `kb` answer. |
| Sources disagree or evidence is missing | Explain the confidence level and show conflicting sources in private chat. Leave unverifiable claims out of the reply. Ask Meera to confirm an unverified financial rule before drafting an answer about it. |
| A safety check fails | Show which check failed and retry once. If the retry passes, show what changed in the private note. |
| The retry also fails | Show a red **Checks failed** banner above private chat. Show both drafts privately, including uncited drafts. Mark each **Checks failed** and **Not sure** and explain why. Meera can edit either attempt or approve one unchanged with a recorded override reason. |
| A sample search or save fails | **Retry search** keeps the customer’s message. **Retry save** keeps Meera’s edits and rating. |

See the [V1 review rules](questions.md#checks-before-meera-sees-it) and [resolution rules](questions.md#when-to-mark-an-issue-as-solved).
