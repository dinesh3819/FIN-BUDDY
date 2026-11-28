import { ActionIcon, Avatar, Badge, Button, Card, Collapse, Group, Table, Tabs, Text, Textarea, ThemeIcon, Tooltip } from '@mantine/core'
import {
  IconArrowBackUp, IconBan, IconCheck, IconHeartHandshake, IconHelpCircle, IconInfoCircle, IconMessageCircle,
  IconRefresh, IconRobot, IconSend2, IconUsersGroup,
} from '@tabler/icons-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api'
import PageHeader from '../components/PageHeader'
import { EmptyState } from '../components/States'
import { humanize, time } from '../lib/format'
import { notifyError } from '../lib/notify'
import { LIMITS } from '../lib/validation'
import { useStore } from '../store'

// Decision states from the failure-handling engine. Colour is never the only cue:
// every badge carries an icon and a text label.
export const ACTION_META = {
  ANSWER: { icon: IconCheck, color: 'teal', cls: 'act-answer', label: 'Answered' },
  ASK: { icon: IconHelpCircle, color: 'yellow', cls: 'act-ask', label: 'Needs clarification' },
  LIMITS: { icon: IconBan, color: 'gray', cls: 'act-limits', label: 'Outside what I can do' },
  HAND_OFF: { icon: IconUsersGroup, color: 'violet', cls: 'act-handoff', label: 'Human hand-off' },
}

// Turns where the user picked an option, confirmed, or supplied requested details.
const USER_RESOLVED = new Set(['user_selected', 'confirmation', 'slot_followup'])

const EXAMPLES = [
  'My card still hasn’t arrived after 2 weeks',
  'What about the interest?',
  'Calculate my EMI',
  'Which stock should I buy?',
  'How do I activate my card? Also what is the exchange rate for euros?',
  'I want to close my bank account',
]

export function DecisionBadge({ action }) {
  const meta = ACTION_META[action] || ACTION_META.ANSWER
  return (
    <Badge className={`act ${meta.cls}`} color={meta.color} variant="light" leftSection={<meta.icon size={12} />}>
      {meta.label}
    </Badge>
  )
}

function Meter({ value, label }) {
  const pct = Math.round((value || 0) * 100)
  return (
    <div className="meter" title={`${label}: ${pct}%`}>
      <Text size="xs" c="dimmed">{label}</Text>
      <span className="meter-track"><span style={{ width: `${pct}%` }} /></span>
      <span className="meter-value">{pct}%</span>
    </div>
  )
}

export function SignalsPanel({ a }) {
  if (!a || !a.prediction) return null
  const p = a.prediction
  const ents = Object.entries(a.entities || {}).filter(([k]) => k !== 'masked')
  const rows = [
    ['Decision', `${a.action}: ${a.reason}`],
    ['Intent', `${a.intent_label || '-'} (${a.intent}, via ${humanize(a.intent_source)})`],
    ['Top candidates', (p.top_k || []).map((k) => `${humanize(k.intent)} ${Math.round(k.p * 100)}%`).join('  ·  ')],
    a.detected?.length > 0 && ['Signals raised', a.detected.map(humanize).join(', ')],
    a.resolved_text && ['Context used', `"${a.resolved_text}"`],
    a.multi_intent?.segments && ['Requests found', a.multi_intent.segments.map((s) => s.label).join(' + ')],
    ents.length > 0 && ['Entities', ents.map(([k, v]) => `${humanize(k)}: ${Array.isArray(v) ? v.map((x) => x.text || x).join(', ') : JSON.stringify(v)}`).join('  ·  ')],
    a.entities?.masked && ['Masked', `${a.entities.masked.map(humanize).join(', ')} (never stored)`],
    a.validation?.checks && ['Validation', `${a.validation.valid ? 'passed' : 'failed'}: ${Object.entries(a.validation.checks).map(([k, v]) => `${v ? 'ok' : 'failed'} ${humanize(k)}`).join(', ')}`],
    ['Processing time', `${a.timings_ms?.total} ms`],
  ].filter(Boolean)
  return (
    <Card className="signals" mt="sm" padding="sm" radius="md" bg="var(--fb-surface)">
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: '6px 16px', marginBottom: 8 }}>
        <Meter value={p.confidence} label="Intent confidence" />
        <Meter value={p.score_gap} label="Top-2 score gap" />
        <Meter value={1 - (p.entropy || 0)} label="Certainty" />
        <Meter value={a.similarity?.intent_similarity} label="Similarity to intent" />
        <Meter value={a.sentiment?.negativity} label="Negativity" />
      </div>
      <Table fz="xs" verticalSpacing={4} horizontalSpacing="xs">
        <Table.Tbody>
          {rows.map(([k, v]) => (
            <Table.Tr key={k}><Table.Td w={130} c="dimmed" fw={600} valign="top">{k}</Table.Td><Table.Td>{v}</Table.Td></Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Card>
  )
}

function AiMessage({ m, tr, onOption, onMentor, busy, isLast }) {
  const [open, setOpen] = useState(false)
  const caveat = { verify: tr('caveat_verify'), not_advice: tr('caveat_not_advice') }[m.caveat]
  return (
    <div className="msg ai">
      <Avatar size={32} radius="xl" color="brand" variant="light"><IconRobot size={18} /></Avatar>
      <div style={{ minWidth: 0, flex: 1 }}>
        <div className="bubble ai">
          <div className="bubble-text">{m.text}</div>
          {caveat && <Text size="xs" c="dimmed" mt={6}>{caveat}</Text>}
          {isLast && m.options?.length > 0 && (
            <Group gap={6} mt="sm">
              {m.options.map((o) => (
                <Button key={o.label} className="chip" size="xs" radius="xl" variant="light" disabled={busy} onClick={() => onOption(o)}>
                  {o.label}
                </Button>
              ))}
            </Group>
          )}
          {m.action === 'HAND_OFF' && m.analysis?.mentor_case_opened && (
            <Button mt="sm" size="xs" leftSection={<IconHeartHandshake size={14} />} onClick={onMentor}>{tr('open_mentor_chat')}</Button>
          )}
        </div>
        <div className="bubble-meta">
          <DecisionBadge action={m.action} />
          {m.failure_category && m.failure_category !== 'NONE' && (
            <Badge className="act act-reason" variant="outline" color="gray">{humanize(m.failure_category)}</Badge>
          )}
          {m.action === 'ANSWER' && (
            <Text size="xs" c="dimmed">
              {USER_RESOLVED.has(m.analysis?.intent_source) ? tr('resolved_by_you') : `${tr('confidence')} ${Math.round(m.confidence * 100)}%`}
            </Text>
          )}
          <Button variant="subtle" size="compact-xs" color="gray" onClick={() => setOpen(!open)} aria-expanded={open}
            leftSection={<IconInfoCircle size={12} />}>{open ? tr('hide_why') : tr('show_why')}</Button>
        </div>
        <Collapse in={open}>{open && <SignalsPanel a={m.analysis} />}</Collapse>
      </div>
    </div>
  )
}

function UserMessage({ m, tr, onRetry, busy }) {
  return (
    <div className="msg user">
      <div className={`bubble user${m.failed ? ' failed' : ''}`}>
        {m.text}
        {m.failed && onRetry && (
          <Group gap={6} mt={6}>
            <Text size="xs" c="red.1">Not sent.</Text>
            <Button className="retry" size="compact-xs" variant="white" color="dark" disabled={busy}
              leftSection={<IconRefresh size={12} />} onClick={() => onRetry(m)}>{tr('retry')}</Button>
          </Group>
        )}
      </div>
    </div>
  )
}

function Composer({ onSend, busy, tr, placeholder }) {
  const [text, setText] = useState('')
  const ref = useRef(null)
  useEffect(() => { if (!busy) ref.current?.focus() }, [busy])
  const trimmed = text.trim()
  const send = () => { if (trimmed && !busy) { onSend(trimmed); setText('') } }
  return (
    <div className="composer">
      <Group gap="sm" align="flex-end" wrap="nowrap">
        <Textarea ref={ref} value={text} onChange={(e) => setText(e.target.value)} placeholder={placeholder} aria-label={placeholder}
          autosize minRows={1} maxRows={5} maxLength={LIMITS.message} style={{ flex: 1 }} radius="md"
          onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send() } }} />
        <Tooltip label={tr('send')}>
          <ActionIcon size={40} radius="md" onClick={send} disabled={!trimmed || busy} aria-label={tr('send')}>
            <IconSend2 size={18} />
          </ActionIcon>
        </Tooltip>
      </Group>
      <Group justify="space-between" mt={6} wrap="nowrap" gap="xs">
        <Text size="xs" c="dimmed" className="hide-xs">Enter to send, Shift + Enter for a new line. Never share your PIN or OTP.</Text>
        {text.length > LIMITS.message * 0.8 && <Text size="xs" c="dimmed" className="tabular char-count">{text.length} / {LIMITS.message}</Text>}
      </Group>
    </div>
  )
}

function MentorLine({ status, tr }) {
  const [msgs, setMsgs] = useState([])
  const [busy, setBusy] = useState(false)
  const logRef = useRef(null)
  useEffect(() => {
    const load = () => api('/api/chat/ngo/history').then((r) => setMsgs(r.messages)).catch(() => {})
    load()
    const id = setInterval(load, 4000)
    return () => clearInterval(id)
  }, [])
  useEffect(() => { logRef.current?.scrollTo(0, logRef.current.scrollHeight) }, [msgs])
  const send = async (text) => {
    setBusy(true)
    try { const r = await api('/api/chat/ngo', { method: 'POST', body: { text } }); setMsgs((m) => [...m, r.message]) }
    catch (e) { notifyError(e) } finally { setBusy(false) }
  }
  return (
    <Card padding={0}>
      <Group px="lg" py="sm" gap="sm" wrap="wrap" style={{ borderBottom: '1px solid var(--fb-border)' }}>
        <ThemeIcon variant="light" color="violet"><IconHeartHandshake size={16} /></ThemeIcon>
        <Text size="sm" fw={500} className="mentor-reason">{status.reason}</Text>
        <Badge color={status.status === 'active' ? 'teal' : 'yellow'} ml="auto">{status.status === 'active' ? 'Mentor connected' : 'Waiting for a mentor'}</Badge>
      </Group>
      <div className="chat-shell">
        <div className="chatlog" ref={logRef}>
          {msgs.length === 0 && <EmptyState icon={IconHeartHandshake} title="Your mentor will reply here" description="Say hello and describe what you need help with." />}
          {msgs.map((m) => (m.sender_type === 'user'
            ? <UserMessage key={m.id} m={m} tr={tr} />
            : (
              <div className="msg mentor" key={m.id}>
                <Avatar size={32} radius="xl" color="violet" variant="light"><IconHeartHandshake size={16} /></Avatar>
                <div><div className="bubble mentor">{m.text}</div><Text size="xs" c="dimmed" mt={4}>Mentor · {time(m.at)}</Text></div>
              </div>
            )))}
        </div>
        <Composer onSend={send} busy={busy} tr={tr} placeholder={tr('type_message')} />
      </div>
    </Card>
  )
}

export default function Chat() {
  const { tr } = useStore()
  const [tab, setTab] = useState('ai')
  const [msgs, setMsgs] = useState([])
  const [ngoStatus, setNgoStatus] = useState(null)
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const logRef = useRef(null)

  const loadStatus = useCallback(() => api('/api/chat/ngo/status').then(setNgoStatus).catch(() => {}), [])
  useEffect(() => {
    api('/api/chat/ai/history').then((r) => setMsgs(r.messages)).catch(notifyError).finally(() => setLoading(false))
    loadStatus()
  }, [loadStatus])
  useEffect(() => { logRef.current?.scrollTo(0, logRef.current.scrollHeight) }, [msgs, busy])

  const send = async (text, intentHint, retryOf) => {
    const tmpId = `tmp${Date.now()}`
    setMsgs((m) => [...m.filter((x) => x.id !== retryOf), { id: tmpId, sender_type: 'user', text, intentHint }])
    setBusy(true)
    try {
      const r = await api('/api/chat/ai', { method: 'POST', body: { text, intent_hint: intentHint || undefined } })
      // Replace the optimistic copy with the masked text the server stored.
      setMsgs((m) => [...m.map((x) => (x.id === tmpId ? { ...x, text: r.reply.analysis?.masked_text || text } : x)), r.reply])
      if (r.mentor_case_opened) loadStatus()
    } catch (e) {
      setMsgs((m) => m.map((x) => (x.id === tmpId ? { ...x, failed: true } : x)))
      notifyError(e, tr('send_failed'))
    } finally { setBusy(false) }
  }

  const reset = async () => {
    try { await api('/api/chat/ai/history', { method: 'DELETE' }); setMsgs([]) } catch (e) { notifyError(e) }
  }

  return (
    <>
      <PageHeader title={tr('chat')} description="Ask about cards, transfers, loans, savings or fraud. When FinBuddy is unsure it asks you instead of guessing."
        actions={tab === 'ai' && msgs.length > 0 && (
          <Button variant="default" leftSection={<IconArrowBackUp size={16} />} onClick={reset}>{tr('new_conversation')}</Button>
        )} />
      <Tabs value={tab} onChange={setTab} keepMounted={false}>
        <Tabs.List mb="md">
          <Tabs.Tab value="ai" leftSection={<IconMessageCircle size={16} />}>{tr('ai_tab')}</Tabs.Tab>
          <Tabs.Tab value="ngo" leftSection={<IconHeartHandshake size={16} />}
            rightSection={ngoStatus?.has_case ? <Badge size="xs" color="red" variant="filled" circle>1</Badge> : null}>{tr('ngo_tab')}</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="ai">
          <Card padding={0}>
            <div className="chat-shell">
              <div className="chatlog" ref={logRef} aria-live="polite">
                {loading && <Text c="dimmed" size="sm" role="status">{tr('loading_chat')}</Text>}
                {!loading && msgs.length === 0 && (
                  <div className="empty-chat">
                    <EmptyState icon={IconRobot} title="How can I help today?" description={tr('chat_intro')} />
                    <Group gap={8} justify="center" maw={760} mx="auto">
                      {EXAMPLES.map((ex) => <Button key={ex} className="chip" size="xs" radius="xl" variant="default" onClick={() => send(ex)}>{ex}</Button>)}
                    </Group>
                  </div>
                )}
                {msgs.map((m, i) => (m.sender_type === 'ai'
                  ? <AiMessage key={m.id} m={m} tr={tr} busy={busy} isLast={i === msgs.length - 1}
                      onOption={(o) => send(o.text || o.label, o.intent)} onMentor={() => setTab('ngo')} />
                  : <UserMessage key={m.id} m={m} tr={tr} busy={busy} onRetry={(x) => send(x.text, x.intentHint, x.id)} />))}
                {busy && (
                  <div className="msg ai typing" role="status" aria-label="FinBuddy is thinking">
                    <Avatar size={32} radius="xl" color="brand" variant="light"><IconRobot size={18} /></Avatar>
                    <div className="bubble ai"><span className="typing-dots"><span /><span /><span /></span></div>
                  </div>
                )}
              </div>
              <Composer onSend={(t) => send(t)} busy={busy} tr={tr} placeholder={tr('type_message')} />
            </div>
          </Card>
        </Tabs.Panel>
        <Tabs.Panel value="ngo">
          {ngoStatus?.has_case ? <MentorLine status={ngoStatus} tr={tr} /> : (
            <Card><EmptyState icon={IconHeartHandshake} title="No mentor assigned" description={tr('no_mentor_case')} /></Card>
          )}
        </Tabs.Panel>
      </Tabs>
    </>
  )
}
