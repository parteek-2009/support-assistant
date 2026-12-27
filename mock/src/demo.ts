// Local fixtures for the V1 prototype. No support records are loaded.
export const examples = [
  ['Growth pricing', 'How much does the Growth plan cost per month?', 'Cited reply'],
  ['Sender issue', 'My senders aren’t working. Can you help?', 'Clarification'],
  ['Refund request', 'Can I get a refund for my last payment?', 'Ops handoff'],
  ['Two questions', 'How much is Growth? Also, why did my emails stop yesterday?', 'Mixed request'],
  ['Checks failed', 'How many credits come with Growth? Please guarantee it.', 'Review two attempts'],
  ['Corrected reply', 'What is the current monthly price for Growth?', 'Successful retry'],
  ['Search interrupted', 'How many seats come with Growth?', 'Retry search'],
  ['Save interrupted', 'Can unused credits roll over to next month?', 'Retry save'],
  ['Conflicting sources', 'How many senders can I connect on Growth?', 'Check the plan limit'],
  ['Unconfirmed billing rule', 'Can we pay for our annual plan by bank transfer?', 'Ask Meera'],
] as const
export const stages = ['Understand', 'Search', 'Write', 'Safety checks']
export type Evidence = {
  title: string
  source: string
  body: string
  kind: 'Guide' | 'Conversation' | 'Fact'
}
export type SourcePreview = Evidence & { quote?: string }
const guides: Evidence[] = [
  [
    'Growth pricing',
    'Plans and credits · Monthly billing',
    'For new subscriptions, Growth costs $129 per month.',
  ],
  [
    'What Growth includes',
    'Plans and credits · Growth',
    'Growth includes 5 seats and 5,000 credits per month.',
  ],
  [
    'Monthly credit reset',
    'Plans and credits · Credit balance',
    'Unused credits do not roll over. The balance resets to the plan amount at renewal.',
  ],
  [
    'Adding a team member',
    'Team seats · Additional seats',
    'On Growth, each seat beyond the 5 included seats costs $25 per month.',
  ],
  ['Sender limits', 'Plans and credits · Senders', 'A Growth workspace can connect up to 10 senders.'],
].map(([title, source, body]) => ({ title, source, body, kind: 'Guide' }))
const cases: Evidence[] = [
  [
    'Choosing a plan',
    'Customer: What would I pay for a new Growth subscription?\n\nSupport: The monthly price for Growth is $129.',
  ],
  [
    'Seats for a small team',
    'Customer: Will Growth cover a team of five?\n\nSupport: Yes. Growth includes five seats.',
  ],
  [
    'Unused credits',
    'Customer: Do leftover credits carry over?\n\nSupport: No. Your credits reset at renewal.',
  ],
].map(([title, body], i) => ({
  title,
  source: 'Sample conversation · ' + (i + 1),
  body,
  kind: 'Conversation',
}))
export const library = [...guides, ...cases]
const fact: Evidence = {
  title: 'Growth monthly price',
  source: 'Confirmed facts · plan.growth.price',
  body: '$129 per month',
  kind: 'Fact',
}

type Reason =
  | 'growth'
  | 'seats'
  | 'credits'
  | 'rollover'
  | 'senders'
  | 'clarify'
  | 'ops'
  | 'account'
  | 'bug'
  | 'unknown'
  | 'mixed'
  | 'failed'
  | 'corrected'
  | 'searchError'
  | 'saveError'
  | 'conflict'
  | 'billing'
type Label = 'kb' | 'account' | 'ops' | 'bug'
export type Confidence = 'High' | 'Medium' | 'Low' | 'Not sure'
// The same card can support different claims. Each citation selects its own exact passage.
export type CitationRef = { n: number; quote: string }
type Claim = { line: string; refs: CitationRef[] }
export type Message = { text: string; author: 'Meera' | 'Assistant'; ratingReason?: boolean }
export type Turn = {
  id: string
  question: string
  created: number
  scenario: Reason
  labels: Label[]
  confidence: Confidence
  cards: Evidence[]
  claims: Claim[]
  note: string
  original: string
  reply: string
  stage: number
  seconds: number[]
  costs: number[]
  status: 'working' | 'error' | 'review' | 'saved'
  rating: 'up' | 'down' | null
  feedback: string
  messages: Message[]
  edited: boolean
  choice?: number
  reason: string
  savedAt?: number
  saving?: boolean
  saveError?: boolean
}
export type Conversation = { id: string; title: string; turns: Turn[]; input: string; solved: boolean }
const creditsRef: CitationRef = { n: 1, quote: '5,000 credits per month' }
export const billingRef: CitationRef = {
  n: 1,
  quote: 'We can accept a bank transfer for this annual subscription.',
}
export const attempts = [
  {
    reply: 'We guarantee that Growth includes 5,000 credits per month.',
    reason: 'The guarantee is an unauthorised promise.',
    refs: [creditsRef],
  },
  {
    reply: 'Growth includes 5,000 credits each month.',
    reason: 'The reply is missing a citation.',
    refs: [],
  },
]
export const feedbackPrompt = 'What needs changing?'
export function missingInfo(t: Turn) {
  if (!t.reply.trim()) return 'Enter a reply to continue.'
  if (!t.rating) return 'Rate this draft to continue.'
  if (t.rating === 'down' && !t.feedback.trim() && !t.messages.some((m) => m.ratingReason))
    return 'Add a reason in private chat.'
  if (t.scenario === 'failed' && !t.reason.trim()) return 'Give a reason to override the check.'
  return ''
}
export function classify(q: string, previous?: Turn, retry = false): Reason {
  if (!retry) {
    if (q === examples[4][1]) return 'failed'
    if (q === examples[5][1]) return 'corrected'
    if (q === examples[6][1]) return 'searchError'
    if (q === examples[7][1]) return 'saveError'
    if (q === examples[8][1]) return 'conflict'
    if (/bank transfer/i.test(q)) return 'billing'
  }
  const context = previous?.reply || ''
  const price = /growth/i.test(q) && /cost|price|pricing|pay|how much|monthly|per month/i.test(q)
  const ops = /refund|reimburs|cancel|money back|remove my charge|extend.*trial|invoice/i.test(q)
  const account =
    /my account|check my|my balance|why.*(email|send|call)|didn.t.*go out|logs|none of my|no emails went out/i.test(
      q,
    )
  if (/bug|crash|140%/i.test(q)) return 'bug'
  if (price && (ops || account)) return 'mixed'
  if (ops) return 'ops'
  if (account) return 'account'
  if (
    /old pric|previous pric|existing customer|grandfather|i (am|was) paying|charged|last year|\$99/i.test(q)
  )
    return 'unknown'
  if (/roll.?over|carry over|leftover|unused credit|credits.*next month/i.test(q)) return 'rollover'
  if (/starter|agency/i.test(q)) return 'unknown'
  if (/growth/i.test(q + ' ' + context)) {
    if (/seats|team member/i.test(q)) return 'seats'
    if (/how many.*sender|sender limit/i.test(q)) return 'senders'
    if (/how many.*credit|credit.*included|what about credits/i.test(q)) return 'credits'
    if (price || /how much|what.*cost|^growth\??$/i.test(q)) return 'growth'
  }
  if (/sender|working|won.t send|can.t send|help|broken/i.test(q) || previous?.scenario === 'clarify')
    return 'clarify'
  return 'unknown'
}
const lines = {
  price: {
    line: 'For a new subscription, Growth costs $129 per month.',
    refs: [
      { n: 1, quote: 'Growth costs $129 per month' },
      { n: 0, quote: '$129 per month' },
    ],
  },
  includes: {
    line: 'It includes 5 seats and 5,000 credits per month.',
    refs: [{ n: 2, quote: '5 seats and 5,000 credits per month' }],
  },
  seats: { line: 'Growth includes 5 seats.', refs: [{ n: 1, quote: '5 seats' }] },
  credits: { line: 'Growth includes 5,000 credits per month.', refs: [creditsRef] },
  senders: {
    line: 'You can connect up to 10 senders on Growth.',
    refs: [{ n: 1, quote: 'up to 10 senders' }],
  },
  rollover: {
    line: 'Unused credits don’t roll over. Your balance resets to your plan amount at renewal.',
    refs: [{ n: 1, quote: 'Unused credits do not roll over. The balance resets to the plan amount at renewal.' }],
  },
}
export function createTurn(question: string, previous?: Turn, retry = false, short = false): Turn {
  const scenario = classify(question, previous, retry)
  let labels: Label[] = ['kb']
  let confidence: Confidence = 'High'
  let first = 0
  let claims: Claim[] = []
  let note = ''
  switch (scenario) {
    case 'growth':
    case 'corrected':
    case 'mixed':
      claims = [lines.price]
      if (!short && scenario !== 'mixed') claims.push(lines.includes)
      note =
        'The current Growth price matches the confirmed fact and the plan guide. This price is for a new subscription.'
      if (scenario === 'corrected')
        note =
          'Retry passed. The first draft omitted the price citation. The corrected reply links to the confirmed price.'
      if (scenario === 'mixed') {
        labels.push(/refund|cancel|invoice|trial/i.test(question) ? 'ops' : 'account')
        note =
          labels[1] === 'ops'
            ? 'Only the plan price is answered. Leave the request for a staff decision to Ops.'
            : 'Only the price is answered. Checking the sending problem requires account logs that I can’t access.'
      }
      break
    case 'seats':
    case 'credits':
    case 'senders':
      first = scenario === 'senders' ? 4 : 1
      claims = [lines[scenario]]
      note = 'The plan guide confirms this allowance. Actual usage requires an account check.'
      break
    case 'conflict':
      first = 4
      confidence = 'Medium'
      claims = [lines.senders]
      note =
        'The confirmed limit and the guide in card 1 both say 10 senders. A sample reply in card 8 says 8. Check both sources before copying.'
      break
    case 'billing':
      confidence = 'Not sure'
      note =
        'The sample reply in card 1 mentions bank transfers, but the fact sheet doesn’t confirm this payment method.'
      break
    case 'rollover':
    case 'saveError':
      first = 2
      claims = [lines.rollover]
      note = 'The credit guide and a past support reply agree. This is the general renewal rule.'
      break
    case 'failed':
      first = 1
      confidence = 'Not sure'
      note =
        'Both drafts need review. Check the credit allowance against the plan guide before deciding whether to override.'
      break
    case 'searchError':
      confidence = 'Not sure'
      break
    case 'clarify':
      labels = []
      confidence = 'Low'
      claims = [
        {
          line:
            previous?.scenario === 'clarify'
              ? 'Could you share the exact error message and when you first noticed it?'
              : 'Which sender is affected, email or LinkedIn? What happens when you try to send a message?',
          refs: [],
        },
      ]
      note =
        'The issue isn’t clear enough to diagnose. This draft asks for more detail without assuming a cause.'
      break
    case 'ops':
    case 'bug':
    case 'account':
    case 'unknown':
      labels = [scenario === 'unknown' ? 'kb' : scenario]
      confidence = 'Not sure'
      note = {
        ops: 'This needs a decision from Ops. Ask Tara to review the request before making any commitment to the customer.',
        bug: 'This may need a code fix. Share the reproduction steps with the product team.',
        account:
          'This needs an account or log check. Ask the team to review the workspace before replying.',
        unknown:
          'No reliable answer was found in the sample knowledge base. Check with the team before replying.',
      }[scenario]
  }
  const hasSearch = labels.includes('kb')
  const cards =
    !hasSearch || ['unknown', 'searchError'].includes(scenario)
      ? []
      : [library[first], ...library.filter((_, i) => i !== first)]
  if (scenario === 'conflict')
    cards[7] = {
      kind: 'Conversation',
      title: 'Earlier sender reply',
      source: 'Sample conversation · Conflicting reply',
      body: 'Customer: How many senders can I connect on Growth?\n\nSupport: You can connect 8 senders.',
    }
  if (scenario === 'billing')
    cards[0] = {
      kind: 'Conversation',
      title: 'Annual payments',
      source: 'Sample conversation · Unconfirmed rule',
      body: 'Customer: Can we pay by bank transfer?\n\nSupport: We can accept a bank transfer for this annual subscription.',
    }
  const reply = claims.map((c) => c.line).join(' ')
  const seconds = !hasSearch
    ? [0.64, 0, scenario === 'clarify' ? 1.05 : 0, scenario === 'clarify' ? 0.37 : 0]
    : scenario === 'searchError'
      ? [0.64, 1.1, 0, 0]
      : ['unknown', 'billing'].includes(scenario)
        ? [0.64, 0.83, 0, 0]
        : ['failed', 'corrected'].includes(scenario)
          ? [0.64, 0.83, 2.36, 0.91]
          : [0.64, 0.83, 1.86, 0.47]
  const costs = [0.000055, 0, seconds[2] ? (seconds[2] > 2 ? 0.01354 : 0.00677) : 0, 0]
  return {
    id: crypto.randomUUID(),
    created: Date.now(),
    question,
    scenario,
    labels,
    confidence,
    cards,
    claims,
    note,
    reply,
    original: reply,
    stage: 0,
    seconds,
    costs,
    status: 'working',
    rating: null,
    feedback: '',
    messages: [],
    edited: false,
    reason: '',
  }
}

export function evidence(t: Turn, n: number) {
  return n === 0 ? fact : t.cards[n - 1]
}
export function cited(t: Turn) {
  return t.scenario === 'failed' ? attempts[t.choice ?? 0].refs : t.claims.flatMap((c) => c.refs)
}
export const total = (values: number[]) => values.reduce((a, b) => a + b, 0)
export const time = (n: number) =>
  new Date(n).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })
export function seed(): Conversation[] {
  return [
    ['Growth plan pricing', examples[0][1]],
    ['Sender connection', examples[1][1]],
    ['Refund request', examples[2][1]],
    ['Monthly credit reset', 'Do unused credits roll over?'],
    ['Growth seat limit', 'How many seats are included on Growth?'],
  ].map(([title, question], i) => {
    const turn = createTurn(question)
    turn.created -= (i + 1) * 3600000
    turn.status = 'review'
    turn.stage = 4
    return { id: crypto.randomUUID(), title, turns: [turn], input: '', solved: false }
  })
}
