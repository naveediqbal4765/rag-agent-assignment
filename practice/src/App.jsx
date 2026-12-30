import { useEffect, useRef, useState } from 'react'

const icons = {
  orbit: (
    <>
      <circle cx="12" cy="12" r="4.5" />
      <ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(-35 12 12)" />
      <circle cx="19.5" cy="6.5" r="1" fill="currentColor" stroke="none" />
    </>
  ),
  spark: <path d="M12 2.8 14.5 9.5 21.2 12 14.5 14.5 12 21.2 9.5 14.5 2.8 12 9.5 9.5Z M19 3v4 M17 5h4" />,
  arrow: <path d="M12 19V5m-6 6 6-6 6 6" />,
  alert: <><circle cx="12" cy="12" r="9" /><path d="M12 7.5v5m0 3.8h.01" /></>,
}

function Icon({ name, size = 20 }) {
  return (
    <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round">
      {icons[name]}
    </svg>
  )
}

function Welcome() {
  return (
    <section className="hr-hero hr-column" aria-labelledby="welcome-title"
      style={{ '--hero-art': `url("${HERO_ART}")` }}>
      <div>
        <div className="hr-eyebrow"><Icon name="spark" size={15} /> Zarqan Logistics</div>
        <h2 id="welcome-title">How can I help<br /><em>with HR today?</em></h2>
        <p>Ask about leave, pay, insurance, travel or anything else at work.</p>
      </div>
    </section>
  )
}

// Sends something to our own server, which runs the assistant. The server streams
// back one JSON event per line, and we pass each one to onEvent as it arrives.
async function send(url, data, onEvent) {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body.error ?? body.detail ?? 'The server did not answer. Is it running?')
  }

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = '' // the start of a line whose end hasn't arrived yet
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += value
    const lines = buffer.split('\n')
    buffer = lines.pop()
    for (const line of lines) {
      if (line) onEvent(JSON.parse(line))
    }
  }
}

// The chunks are Markdown. Hide the marks that only make sense to a program.
function plainText(markdown) {
  return markdown
    .replaceAll('**', '')
    .replace(/^\|[ |-]+\|\n/gm, '') // the line under a table's header
    .replace(/^\| ?| ?\|$/gm, '')
}

// Shows an answer. Each [2] in the text becomes a button that opens source 2.
function Answer({ text, sources }) {
  const [open, setOpen] = useState(null)
  const source = sources[open]

  function show(part) {
    const match = part.match(/^\[([\d, ]+)\]$/)
    if (!match) return part
    return match[1].split(',').map((piece) => {
      const number = Number(piece)
      if (!sources[number]) return null // the model made this number up
      return (
        <button
          key={number}
          className="hr-cite"
          type="button"
          aria-label={`Source ${number}: ${sources[number].title}`}
          aria-expanded={open === number}
          onClick={() => setOpen(open === number ? null : number)}
        >
          {number}
        </button>
      )
    })
  }

  return (
    <div className="hr-bubble">
      {text.split(/(\[\d+(?:, *\d+)*\])/).map((part, index) => (
        <span key={index}>{show(part)}</span>
      ))}
      {source && (
        <aside className="hr-source">
          <strong>{source.title}</strong>
          <small>
            {source.heading} · {source.code}, version {source.version}
            {source.page && `, page ${source.page}`}
          </small>
          <p>{plainText(source.text)}</p>
        </aside>
      )}
    </div>
  )
}

// The assistant wants to send something. Show exactly what, and wait for an answer.
function Approval({ message, onAnswer }) {
  return (
    <div className="hr-bubble hr-approval">
      <strong>Send this to the HR Helpdesk?</strong>
      <p>{message.text}</p>
      {message.answer ? (
        <small>{message.answer}</small>
      ) : (
        <div className="hr-approval-actions">
          <button type="button" onClick={() => onAnswer(true)}>Send</button>
          <button type="button" onClick={() => onAnswer(false)}>
            Don't send
          </button>
        </div>
      )}
    </div>
  )
}

function ChatEntry({ role, children }) {
  return (
    <article className={`hr-entry hr-entry-${role}`}>
      {role !== 'user' && (
        <span className="hr-avatar"><Icon name={role === 'agent' ? 'orbit' : 'alert'} size={19} /></span>
      )}
      <div className="hr-entry-content">
        <h2>{role === 'user' ? 'You' : 'HR assistant'}</h2>
        {children}
      </div>
    </article>
  )
}

const TOOL_LABELS = {
  search_documents: (args) => `Searching: ${args.question}`,
  get_my_details: () => 'Looking up your grade and site',
  send_to_hr: () => 'Preparing a message to HR',
}

export default function App() {
  const [employees, setEmployees] = useState([])
  const [employee, setEmployee] = useState('sana') // who is asking
  const [thread, setThread] = useState(() => crypto.randomUUID()) // this conversation
  const [messages, setMessages] = useState([]) // what the page shows
  const [draft, setDraft] = useState('') // what is typed in the box
  const [waiting, setWaiting] = useState(false)
  const scrollRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    let timer
    // The server needs some seconds to start, so keep trying until it answers.
    async function load(triesLeft) {
      const response = await fetch('/api/employees').catch(() => null)
      if (response?.ok) setEmployees(await response.json())
      else if (triesLeft > 0) timer = setTimeout(load, 1000, triesLeft - 1)
      else addMessage('error', 'The server did not answer. Is it running?')
    }
    load(30)
    return () => clearTimeout(timer)
  }, [])

  useEffect(() => {
    const viewport = scrollRef.current
    if (messages.some((message) => message.role === 'user')) {
      viewport.scrollTop = viewport.scrollHeight
    }
  }, [messages, waiting])

  useEffect(() => {
    const input = inputRef.current
    input.style.height = 'auto'
    input.style.height = `${Math.min(input.scrollHeight, 148)}px`
  }, [draft])

  function addMessage(role, text) {
    setMessages((current) => [...current, { role, text }])
  }

  // A piece of the answer: add it to the agent's last message, or start a new one.
  function addText(text, sources) {
    setMessages((current) => {
      const last = current.at(-1)
      if (last?.role !== 'agent') return [...current, { role: 'agent', text, sources }]
      return [...current.slice(0, -1), { ...last, text: last.text + text }]
    })
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const message = draft.trim()
    if (!message || waiting || asking) return

    // The conversation so far, without tool lines and errors. From lecture 8 on, the
    // server remembers the conversation itself, and uses only the thread.
    const history = messages
      .filter((m) => m.role === 'user' || m.role === 'agent')
      .map(({ role, text }) => ({ role, text }))

    addMessage('user', message)
    setDraft('')
    await run('/api/chat', { message, history })
  }

  async function handleApproval(approved) {
    const answer = approved ? 'You sent this.' : "You didn't send this."
    setMessages((current) => [...current.slice(0, -1), { ...current.at(-1), answer }])
    await run('/api/approval', { approved })
  }

  // Sends it, and shows everything that comes back.
  async function run(url, data) {
    // The sources by number. An answer may also cite one from earlier.
    const sources = { ...messages.findLast((m) => m.sources)?.sources }
    function handleEvent(event) {
      if (event.type === 'token') addText(event.text, sources)
      if (event.type === 'source') sources[event.number] = event
      if (event.type === 'tool_start') {
        addMessage('tool', TOOL_LABELS[event.name]?.(event.args) ?? `Using ${event.name}`)
      }
      if (event.type === 'approval') addMessage('approval', event.question)
      if (event.type === 'error') addMessage('error', event.error)
    }

    setWaiting(true)
    try {
      await send(url, { ...data, employee, thread }, handleEvent)
    } catch (error) {
      addMessage('error', error.message)
    } finally {
      setWaiting(false)
    }
  }

  // Another person starts a new conversation: they mustn't see the old answers.
  function handleEmployee(event) {
    setEmployee(event.target.value)
    setMessages([])
    setThread(crypto.randomUUID())
  }

  const last = messages.at(-1)
  const writing = last?.role === 'agent'
  const asking = last?.role === 'approval' && !last.answer
  const showWelcome = !messages.some((message) => message.role === 'user')

  return (
    <main className="hr-workspace">
      <style>{workspaceStyles}</style>
      <header className="hr-workspace-bar">
        <div className="hr-brand">
          <span className="hr-brand-mark"><Icon name="orbit" size={22} /></span>
          <h1>HR assistant<span>.</span></h1>
        </div>
        <div className="hr-workspace-controls">
          <label className="hr-employee">
            <span>You are</span>
            <select aria-label="You are" value={employee} onChange={handleEmployee} disabled={waiting}>
              {employees.length === 0 && <option value={employee}>Select employee</option>}
              {employees.map((person) => (
                <option key={person.id} value={person.id}>
                  {person.name}, {person.job} ({person.grade}, {person.site})
                </option>
              ))}
            </select>
          </label>
          <span className="hr-model"><Icon name="spark" size={15} /> Gemini Flash Lite</span>
        </div>
      </header>

      <div className="hr-scroll" ref={scrollRef}>
        {showWelcome && <Welcome />}
        {(messages.length > 0 || waiting) && (
          <div className="hr-conversation hr-column" role="log" aria-label="Conversation">
            {messages.map((message, index) => message.role === 'tool' ? (
              <div className="hr-tool" key={index}>{message.text}</div>
            ) : (
              <ChatEntry role={message.role} key={index}>
                {message.role === 'agent' ? (
                  <Answer text={message.text} sources={message.sources} />
                ) : message.role === 'approval' ? (
                  <Approval message={message} onAnswer={handleApproval} />
                ) : (
                  <p className="hr-bubble">{message.text}</p>
                )}
              </ChatEntry>
            ))}
            {waiting && !writing && !asking && (
              <ChatEntry role="agent">
                <p className="hr-bubble hr-thinking" role="status">Working on it…</p>
              </ChatEntry>
            )}
          </div>
        )}
      </div>

      <div className="hr-composer-area hr-column">
        <form className="hr-composer" onSubmit={handleSubmit}>
          <textarea
            ref={inputRef}
            aria-label="Your question"
            placeholder="Ask the HR assistant…"
            enterKeyHint="send"
            rows={1}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault()
                event.currentTarget.form.requestSubmit()
              }
            }}
          />
          <button className="hr-send" type="submit" aria-label="Send message"
            disabled={waiting || asking || !draft.trim()}>
            <Icon name="arrow" />
          </button>
        </form>
      </div>
    </main>
  )
}

const workspaceStyles = `
.hr-workspace {
  --ink: #221a35;
  --muted: #6e667e;
  --line: #e9e5f0;
  --violet: #6945dc;
  --violet-deep: #5730cc;
  --gutter: clamp(24px, 4vw, 64px);
  display: grid;
  grid-template-rows: 67px minmax(0, 1fr) auto;
  max-width: none;
  height: 100dvh;
  margin: 0;
  padding: 0;
  overflow: hidden;
  background: radial-gradient(ellipse at 48% 14%, #f5f1ff 0%, #faf9fd 58%);
  color: var(--ink);
  font-family: Inter, "Segoe UI", system-ui, sans-serif;
}

.hr-workspace-bar {
  display: flex;
  flex-wrap: nowrap;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin: 0;
  padding: 0 clamp(16px, 4vw, 44px);
  border-bottom: 1px solid var(--line);
  background: #fff;
}

.hr-brand, .hr-workspace-controls, .hr-employee, .hr-model, .hr-eyebrow {
  display: flex;
  align-items: center;
}

.hr-brand { flex: none; gap: 8px; }

.hr-brand h1 {
  font-size: 24px;
  font-weight: 750;
  letter-spacing: -.065em;
  line-height: 1;
}

.hr-brand h1 span, .hr-model svg { color: var(--violet); }

.hr-brand-mark, .hr-avatar {
  display: grid;
  flex: none;
  width: 35px;
  height: 35px;
  place-items: center;
  border-radius: 10px;
}

.hr-brand-mark {
  border: 1px solid #885ff2;
  background: linear-gradient(145deg, #9872ff, #6039d4 78%);
  color: #fff;
  box-shadow: 0 3px 8px #6945dc29;
}

.hr-workspace-controls { min-width: 0; gap: 14px; }

.hr-employee {
  min-width: 0;
  gap: 8px;
  color: var(--muted);
  font-size: 12px;
  white-space: nowrap;
}

.hr-employee select {
  width: 100%;
  min-width: 0;
  max-width: 290px;
  padding: 7px 8px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #fff;
  color: var(--ink);
  text-overflow: ellipsis;
}

.hr-model {
  flex: none;
  gap: 6px;
  padding: 6px 10px;
  border: 1px solid #e9e0ff;
  border-radius: 999px;
  background: #f8f5ff;
  color: #5235a3;
  font-size: 11px;
  font-weight: 650;
}

.hr-workspace :is(button, select):focus-visible {
  outline: 2px solid var(--violet);
  outline-offset: 3px;
}

.hr-scroll {
  min-height: 0;
  overflow: auto;
  scrollbar-width: thin;
  scrollbar-gutter: stable both-edges;
}

.hr-column {
  width: min(980px, calc(100% - 2 * var(--gutter)));
  margin-inline: auto;
}

.hr-hero {
  display: flex;
  align-items: center;
  min-height: 280px;
  margin-block: clamp(25px, 5vh, 46px) 24px;
  padding: 34px clamp(27px, 4vw, 52px);
  border: 1px solid #261747;
  border-radius: 22px;
  background-color: #170c2d;
  background-image:
    linear-gradient(90deg, #170d2c 0%, #170d2c 17%, #170d2ce0 34%, #170d2c24 58%, transparent 72%),
    var(--hero-art);
  background-position: center, right center;
  background-size: 100% 100%, auto 142%;
  background-repeat: no-repeat;
  box-shadow: 0 12px 30px #331c6e20, 0 2px 5px #2a174322;
  color: #fff;
}

.hr-eyebrow {
  gap: 7px;
  margin-bottom: 14px;
  color: #d9c3ff;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: .16em;
  text-transform: uppercase;
}

.hr-hero h2 {
  margin: 0;
  font-size: clamp(38px, 4.3vw, 63px);
  font-weight: 720;
  letter-spacing: -.065em;
  line-height: .99;
}

.hr-hero h2 em { color: #c5a8ff; font-style: normal; }

.hr-hero p {
  max-width: 330px;
  margin: 16px 0 0;
  color: #ddd0ef;
  font-size: 14px;
  line-height: 1.55;
}

.hr-conversation {
  display: flex;
  flex-direction: column;
  gap: 25px;
  padding-block: 34px 25px;
}

.hr-hero + .hr-conversation { padding-top: 0; }
.hr-entry { display: flex; align-items: flex-start; gap: 11px; }
.hr-entry-user { justify-content: flex-end; }

.hr-avatar {
  border: 1px solid #e7dcff;
  background: #efe7ff;
  color: var(--violet);
}

.hr-entry-content { min-width: 0; max-width: min(87%, 710px); }

.hr-entry-content h2 {
  margin: 0 0 6px;
  color: #584a6b;
  font-size: 12px;
  font-weight: 700;
}

.hr-entry-user h2 { text-align: right; }

.hr-bubble {
  margin: 0;
  padding: 12px 15px;
  border: 1px solid var(--line);
  border-radius: 3px 15px 15px;
  background: #fff;
  font-size: 14px;
  line-height: 1.65;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}

.hr-entry-user .hr-bubble {
  border-color: #e6dbff;
  border-radius: 15px 3px 15px 15px;
  background: #efe8ff;
  color: #382164;
}

.hr-entry-error :is(.hr-bubble, .hr-avatar) {
  border-color: #f3dbe2;
  background: #fff3f6;
  color: #972f4c;
}

.hr-tool, .hr-thinking {
  color: var(--muted);
  font-size: 13px;
}

.hr-tool { margin-inline-start: 46px; }

.hr-cite {
  margin-inline: 2px;
  padding: 0 6px;
  border: 1px solid #e6dbff;
  border-radius: 6px;
  background: #efe8ff;
  color: #4d3194;
  font-size: 12px;
}

.hr-cite[aria-expanded="true"] { border-color: var(--violet); }

.hr-source {
  margin-top: 12px;
  padding: 10px 12px;
  border-inline-start: 3px solid var(--violet);
  border-radius: 0 8px 8px 0;
  background: #f8f5ff;
}

.hr-source small { display: block; color: var(--muted); }

.hr-source p {
  max-height: 14rem;
  margin: 6px 0 0;
  overflow: auto;
}

.hr-approval { border-color: #ddd1fc; }
.hr-approval p { margin: 6px 0 12px; }
.hr-approval-actions { display: flex; flex-wrap: wrap; gap: 8px; }

.hr-approval-actions button {
  min-height: 36px;
  padding: 6px 14px;
  border: 1px solid #ddd1fc;
  border-radius: 8px;
  background: #fff;
  color: var(--ink);
  font-size: 13px;
  font-weight: 650;
}

.hr-approval-actions button:first-child {
  border-color: var(--violet);
  background: var(--violet);
  color: #fff;
}

.hr-approval-actions button:first-child:hover, .hr-send:not(:disabled):hover {
  background: var(--violet-deep);
}

.hr-approval-actions button:last-child:hover { background: #f5f1ff; }

.hr-composer-area {
  padding-block: 12px max(16px, env(safe-area-inset-bottom));
}

.hr-composer {
  display: grid;
  justify-items: end;
  gap: 0;
  padding: 13px 11px 10px 15px;
  border: 1px solid #e4ddef;
  border-radius: 17px;
  background: #fff;
  box-shadow: 0 5px 20px #3322540a, 0 1px 2px #3322540b;
}

.hr-composer:focus-within {
  border-color: #ae94f5;
  box-shadow: 0 0 0 3px #e8deff, 0 5px 20px #3322540a;
}

.hr-composer textarea {
  display: block;
  width: 100%;
  min-height: 26px;
  max-height: 148px;
  padding: 1px 4px 0 0;
  border: 0;
  outline: 0;
  background: transparent;
  color: var(--ink);
  font: 15px/24px Inter, "Segoe UI", system-ui, sans-serif;
  resize: none;
}

.hr-composer textarea::placeholder { color: #756b84; opacity: 1; }

.hr-send {
  display: grid;
  width: 38px;
  height: 38px;
  place-items: center;
  padding: 0;
  border: 1px solid transparent;
  border-radius: 10px;
  background: var(--violet);
  color: #fff;
}

.hr-send:disabled {
  border-color: #e8dfff;
  background: #eee8ff;
  color: #7259b0;
  opacity: 1;
}

@media (max-width: 1100px) {
  .hr-hero { background-size: 100% 100%, auto 128%; }
}

@media (max-width: 680px) {
  .hr-model { display: none; }
}

@media (max-width: 560px) {
  .hr-workspace {
    --gutter: 16px;
    grid-template-rows: 55px minmax(0, 1fr) auto;
  }
  .hr-workspace-bar { gap: 9px; padding-inline: 12px; }
  .hr-brand { gap: 6px; }
  .hr-brand h1 { font-size: 18px; }
  .hr-brand-mark { width: 30px; height: 30px; }
  .hr-employee > span { display: none; }
  .hr-scroll { scrollbar-gutter: auto; }
  .hr-hero {
    min-height: 227px;
    margin-top: 17px;
    padding: 25px 19px;
    border-radius: 17px;
    background-image:
      linear-gradient(90deg, #170d2cf7 0%, #170d2cdd 33%, #170d2c98 64%, #170d2c36 100%),
      var(--hero-art);
    background-position: center, right -78px center;
    background-size: 100% 100%, auto 119%;
  }
  .hr-hero h2 { font-size: clamp(29px, 8vw, 45px); }
  .hr-hero p { max-width: 240px; font-size: 13px; }
  .hr-conversation { padding-block: 23px 15px; }
  .hr-composer-area { padding-top: 8px; }
  .hr-composer { padding: 9px 8px 8px 12px; }
  .hr-composer textarea { font-size: 16px; }
  .hr-send { width: 35px; height: 35px; }
}
`

// The reference artwork is embedded so the UI update stays in this file.
const HERO_ART = 'data:image/webp;base64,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'
