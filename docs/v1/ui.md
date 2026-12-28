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

The mockup starts with 24 drafts, an average of 3.8 seconds and 92% positive feedback. These simulated figures update as Meera generates and rates drafts. The [V1 time budget](questions.md#time-budget) applies to the running app.

### 4. Conversations

The five sample conversations open directly in review. New conversations use the selected example or the first customer message as their title. Follow-ups use the same history and leave the solved status unchanged.

### 5. Citations and evidence

Place every clickable citation beside the sentence it supports. If two sources support one sentence, show both. A numbered citation opens the corresponding card excerpt in a dialog. The document icon opens the confirmed fact excerpt.

For a knowledge base answer, show all eight cards supplied to the writer. **Cited** and **Not cited** describe which cards the original draft linked to. Meera can inspect any card.

**After an edit**, keep the original sources available and show “Edited · Check the original sources against your changes.” Meera checks the meaning of the evidence and the new wording herself. V1 does not automatically verify semantic support or rerun checks on her edits.

### 6. Smaller screens

At **1,100 pixels wide or less**, replace the right panel with a **Sources** button that opens the cards and generation details together. On mobile, a menu opens the navigation rail and conversation sidebar.

### 7. Rating and finalising a reply

- Meera edits the draft in place. Keep **Done** disabled until she gives a thumbs up or down and supplies any required reasons.
- **Thumbs up** allows an optional comment. **Thumbs down** prompts “What needs changing?” in private chat. Meera must enter a reason after rating. She can submit it in chat or type it and press **Done** directly. Earlier chat messages don’t count.
- Failed checks cannot be overridden. If a retry fails, show the final attempt privately with its failure reason and no finalisation controls.
- **Done** saves the final reply and reveals **Copy**. Keep the original draft, rating and feedback for review. **Copy** includes only the final customer text. Exclude citation markers, source links, private notes, feedback and generation details.
- **Edit** and **Preview** are available before **Done**. Once saved, the final reply is read-only.

### 8. Private chat

Use the same screen for the draft and private chat. Keep confidence explanations, warnings, unanswered questions, conflicting evidence and feedback in private chat.

**Mockup.** Private chat acknowledges a submitted comment. **Done** also saves any unsent feedback. Meera can check her comment in **Review details**. The mockup keeps feedback only for this session and sends nothing to Langfuse.

**Planned V1.** Store the rating, reason, feedback and final wording alongside the original draft. Link the [feedback](questions.md#trust-and-feedback) to the draft’s Langfuse trace when available, after masking personal data. Save in Neon even if tracing fails. Comments require no model call and never change future instructions or knowledge base content. An [unconfirmed financial rule](questions.md#when-a-financial-rule-is-unconfirmed) stays unanswered. Show **Not sure** and leave it for Meera.

### 9. Conversation history

The latest saved reply has **Review details** and **Copy**. Earlier turns retain the timestamped question and final copyable reply or the private explanation for an unanswered question. Use Meera’s saved wording for follow-ups.

Use **It is solved** beside the title to mark the conversation solved. Clicking **Solved** clears the status. Only Meera can change it. Pasting a confirmation, saving, copying, waiting or drafting a follow-up leaves it unchanged.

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
- **Generation details.** Use a dark smoked-glass panel with subtle blue reflections. Give both right-hand panels the same width, corner radius and shadow depth, a soft gradient behind them and an **18px gap**. Show each stage’s icon, time and estimated AI cost. Animate the coloured bars in proportion to stage time. Emphasise the total wait and estimated AI cost, including both attempts on a retry. Label demo figures **Simulated**.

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
| [![Editable reply above private chat with cards and timings on the right](04-draft-and-feedback.jpeg)](04-draft-and-feedback.jpeg) | **4. Draft and feedback**<br>Each inline citation opens the exact card or confirmed fact supporting that sentence. Mark each of the eight cards **Cited** or **Not cited** once the reply is ready. Keep the label and **High**, **Medium** or **Low** confidence outside the editable reply. Under the stage breakdown, show the estimated AI cost and actual time from clicking **Draft** to seeing the checked result. This includes network and display time, so it can exceed the sum of the stages. |
| [![Original sketch of the saved reply and follow-up box](05-after-done.jpeg)](05-after-done.jpeg) | **5. After Done**<br>Show the timestamped question and read-only final reply with **Review details** and **Copy**. Omit the sketch’s Edit button. Meera sends the reply herself. Keep the follow-up box and manual solved control. |

## Review and feedback on the same screen

| When | What changes |
| --- | --- |
| The question is unclear | Put a clarification question in the reply box. Explain what’s missing in the private note below it. |
| A question needs account access, a bug fix or a staff decision | Label it `account`, `bug` or `ops`. Leave that question unanswered and explain privately why it needs a person. For a mixed message, draft only the supported `kb` answer. |
| Sources disagree or evidence is missing | Explain the uncertainty privately. For unresolved claims or an unconfirmed financial rule, show **Not sure** and leave that part unanswered. |
| A safety check fails | Show which check failed and retry once. If the retry passes, show what changed in the private note. |
| The retry also fails | Show the red **Checks failed** banner. Show only the final attempt privately, with **Not sure** and the failure reason. Keep the text read-only without Edit, Done, Copy or approval actions. |
| A sample search or save fails | **Retry search** keeps the customer’s message. **Retry save** keeps Meera’s edits and rating. |

See the [V1 review rules](questions.md#checks-before-meera-sees-it) and [resolution rules](questions.md#when-to-mark-an-issue-as-solved).

## Service outages

For V1, keep unsaved text and choices in the open tab’s memory. When work is at risk, warn Meera, “Your changes haven’t been saved. Keep this tab open and try again. Refreshing or closing it may lose your changes.” Previously saved history remains in Neon. Do not keep a permanent browser copy.

| What stopped working | What Meera sees and can do |
| --- | --- |
| Luna · Understand | Keep the pasted message visible. Explain that understanding failed. Offer **Retry**. Wait for Luna before assigning a label or searching. |
| Terra · Write | Keep the message, Luna’s result and retrieved cards. Offer **Retry writing**. Reuse that work and run the checks on the new draft. |
| Neon · Search | Keep the message and Luna’s result. Explain that search failed. Offer **Retry search** before drafting. |
| FastEmbed · Search | Explain that full search is unavailable. Keep the message and Luna’s result. Offer **Retry search** when both search methods are available. |
| Neon · Save | Keep the original draft, edits, rating, reason and comments visible. Offer **Retry save** without generating again. Enable **Copy** only after the save succeeds. |
| Langfuse · Tracking | Show the checked draft, elapsed time and estimated AI cost as usual. Indicate that detailed tracking is unavailable. Meera can still rate, edit and save in Neon. |
| Railway · App | A new visit may show a connection error. In an open tab, keep unsaved work visible if possible, show that the app is temporarily unavailable and offer **Retry** without refreshing. Wait for confirmation before reporting a completed draft or save. |

These manual retries are separate from the [single automatic correction](questions.md#checks-before-meera-sees-it). The [prewritten failure cases](questions.md#testing-safety-failures) run in tests only. There is no test button in the live app.
