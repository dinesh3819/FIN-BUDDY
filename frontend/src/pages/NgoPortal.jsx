import { ActionIcon, Avatar, Badge, Button, Card, Grid, Group, List, ScrollArea, Stack, Text, TextInput, Title, UnstyledButton } from '@mantine/core'
import { IconAlertCircle, IconCheck, IconCircleCheck, IconInbox, IconMessageCircle, IconSend2 } from '@tabler/icons-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api'
import PageHeader from '../components/PageHeader'
import { EmptyState, LoadingState } from '../components/States'
import { TIER_COLOR, tierLabel, time } from '../lib/format'
import { notifyError, notifySuccess } from '../lib/notify'
import { LIMITS } from '../lib/validation'
import { useStore } from '../store'

function CaseChat({ caseId, userName }) {
  const [messages, setMessages] = useState([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const logRef = useRef(null)
  const load = useCallback(() => api(`/api/ngo/cases/${caseId}/messages`).then((r) => setMessages(r.messages)).catch(() => {}), [caseId])
  useEffect(() => { load(); const id = setInterval(load, 4000); return () => clearInterval(id) }, [load])
  useEffect(() => { logRef.current?.scrollTo(0, logRef.current.scrollHeight) }, [messages])
  const send = async (e) => {
    e.preventDefault()
    const value = text.trim()
    if (!value || busy) return
    setBusy(true)
    try { await api(`/api/ngo/cases/${caseId}/message`, { method: 'POST', body: { text: value } }); setText(''); load() }
    catch (err) { notifyError(err) } finally { setBusy(false) }
  }
  return (
    <Card padding={0} mt="md">
      <div className="chatlog" ref={logRef} style={{ height: 320 }}>
        {messages.length === 0 && <EmptyState icon={IconMessageCircle} title="No messages yet" description={`Introduce yourself to ${userName}.`} />}
        {messages.map((m) => {
          const mine = m.sender_type === 'mentor'
          return (
            <div key={m.id} className={`msg ${mine ? 'user' : 'ai'}`}>
              <div>
                <div className={`bubble ${mine ? 'user' : 'ai'}`}>{m.text}</div>
                <Text size="xs" c="dimmed" mt={4} ta={mine ? 'right' : 'left'}>{mine ? 'You' : userName} · {time(m.at)}</Text>
              </div>
            </div>
          )
        })}
      </div>
      <form onSubmit={send} className="composer">
        <Group gap="sm" wrap="nowrap">
          <TextInput style={{ flex: 1 }} value={text} maxLength={LIMITS.message} placeholder="Write a message" aria-label="Message"
            onChange={(e) => setText(e.target.value)} />
          <ActionIcon type="submit" size={36} disabled={!text.trim() || busy} aria-label="Send"><IconSend2 size={18} /></ActionIcon>
        </Group>
      </form>
    </Card>
  )
}

export default function NgoPortal() {
  const { user } = useStore()
  const [cases, setCases] = useState(null)
  const [detail, setDetail] = useState(null)
  const [busy, setBusy] = useState(false)

  const loadCases = useCallback(() => api('/api/ngo/cases').then((r) => setCases(r.cases)).catch((e) => { notifyError(e); setCases([]) }), [])
  useEffect(() => { loadCases(); const id = setInterval(loadCases, 8000); return () => clearInterval(id) }, [loadCases])

  const openCase = async (id) => {
    try { setDetail(await api(`/api/ngo/cases/${id}`)) } catch (e) { notifyError(e) }
  }
  const act = async (action) => {
    setBusy(true)
    try {
      await api(`/api/ngo/cases/${detail.case_id}/${action}`, { method: 'POST' })
      notifySuccess(action === 'accept' ? 'Case accepted. You can now chat with the user.' : 'Case resolved.')
      if (action === 'resolve') setDetail(null); else openCase(detail.case_id)
      loadCases()
    } catch (e) { notifyError(e) } finally { setBusy(false) }
  }

  const current = detail && cases?.find((c) => c.case_id === detail.case_id)
  const accepted = current?.mine && current?.status === 'active'

  return (
    <>
      <PageHeader title="Case queue" description={`Signed in as ${user.name}. Users appear here only while they have mentor sharing switched on.`} />
      <Grid gutter="lg">
        <Grid.Col span={{ base: 12, md: 4 }}>
          <Card padding="sm">
            <Group justify="space-between" px="xs" py={6}>
              <Text fw={600}>Open cases</Text><Badge variant="light">{cases?.length ?? 0}</Badge>
            </Group>
            {cases === null ? <LoadingState /> : cases.length === 0 ? (
              <EmptyState icon={IconInbox} title="No open cases" description="New cases appear automatically." />
            ) : (
              <ScrollArea.Autosize mah={560}>
                <Stack gap={6}>
                  {cases.map((c) => (
                    <UnstyledButton key={c.case_id} className="option-card" data-selected={detail?.case_id === c.case_id || undefined}
                      onClick={() => openCase(c.case_id)}>
                      <Group justify="space-between" wrap="nowrap" mb={4}>
                        <Text fw={600} size="sm" truncate>{c.user_name}</Text>
                        <Badge size="sm" color={c.status === 'active' ? 'teal' : 'orange'}>{c.status === 'active' ? 'Active' : 'New'}</Badge>
                      </Group>
                      <Text size="xs" c="dimmed" lineClamp={2}>{c.reason}</Text>
                      <Text size="xs" c="dimmed" mt={4}>Language: {c.language.toUpperCase()}</Text>
                    </UnstyledButton>
                  ))}
                </Stack>
              </ScrollArea.Autosize>
            )}
          </Card>
        </Grid.Col>
        <Grid.Col span={{ base: 12, md: 8 }}>
          {!detail ? (
            <Card><EmptyState icon={IconMessageCircle} title="Select a case" description="Open a case to review the dossier and talk with the user." /></Card>
          ) : (
            <Card>
              <Group justify="space-between" align="flex-start" wrap="wrap" gap="sm">
                <Group gap="sm" wrap="nowrap">
                  <Avatar color="brand" radius="xl">{detail.user.name.slice(0, 2).toUpperCase()}</Avatar>
                  <div>
                    <Title order={3}>{detail.user.name}</Title>
                    <Group gap={6} mt={4}>
                      <Badge color={TIER_COLOR[detail.user.tier]}>{tierLabel(detail.user.tier)}</Badge>
                      <Badge variant="outline" color="gray">{detail.user.language.toUpperCase()}</Badge>
                    </Group>
                  </div>
                </Group>
                {accepted
                  ? <Button variant="default" leftSection={<IconCircleCheck size={16} />} loading={busy} onClick={() => act('resolve')}>Mark resolved</Button>
                  : <Button leftSection={<IconCheck size={16} />} loading={busy} onClick={() => act('accept')}>Accept case</Button>}
              </Group>
              <Group gap={6} mt="md" c="dimmed"><IconAlertCircle size={16} /><Text size="sm">{detail.reason}</Text></Group>
              <Text fw={600} mt="lg" mb={6}>Dossier</Text>
              {detail.dossier.struggles?.length ? (
                <List size="sm" spacing={4}>
                  {detail.dossier.struggles.map((s, i) => <List.Item key={i}>Struggling with <b>{s.concept.replace(/_/g, ' ')}</b> ({s.attempts} attempts)</List.Item>)}
                </List>
              ) : <Text size="sm" c="dimmed">No repeated struggles recorded.</Text>}
              {detail.dossier.recent_quizzes?.length > 0 && (
                <Text size="sm" c="dimmed" mt="xs">Recent quizzes: {detail.dossier.recent_quizzes.map((q) => `${q.lesson} ${q.score}`).join(', ')}</Text>
              )}
              {detail.dossier.chat_handoff?.recent_messages?.length > 0 && (
                <>
                  <Text fw={600} mt="md" mb={6}>Recent questions to the assistant</Text>
                  <List size="sm" spacing={4}>{detail.dossier.chat_handoff.recent_messages.map((m, i) => <List.Item key={i}>{m}</List.Item>)}</List>
                </>
              )}
              {accepted && <CaseChat caseId={detail.case_id} userName={detail.user.name} />}
            </Card>
          )}
        </Grid.Col>
      </Grid>
    </>
  )
}
