import { Alert, Badge, Button, Card, Grid, Group, List, Stack, Text, Textarea, ThemeIcon, Title } from '@mantine/core'
import { useForm } from '@mantine/form'
import {
  IconAlertOctagon, IconAlertTriangle, IconDeviceMobileMessage, IconEyeOff, IconFlag, IconPointer, IconShieldCheck,
} from '@tabler/icons-react'
import { useEffect, useState } from 'react'
import { api } from '../api'
import PageHeader from '../components/PageHeader'
import { EmptyState } from '../components/States'
import { signed } from '../lib/format'
import { notifyError } from '../lib/notify'
import { LIMITS } from '../lib/validation'
import { useStore } from '../store'

const VERDICT = {
  dangerous: { color: 'red', icon: IconAlertOctagon, label: 'Dangerous' },
  suspicious: { color: 'orange', icon: IconAlertTriangle, label: 'Suspicious' },
  likely_safe: { color: 'teal', icon: IconShieldCheck, label: 'Likely safe' },
}

function Checker({ tr }) {
  const [verdict, setVerdict] = useState(null)
  const [busy, setBusy] = useState(false)
  const form = useForm({
    initialValues: { content: '' },
    validate: {
      content: (v) => (!v.trim() ? 'Paste a message or link to check'
        : v.length > LIMITS.longText ? `Keep it under ${LIMITS.longText} characters` : null),
    },
  })
  const submit = form.onSubmit(async ({ content }) => {
    setBusy(true)
    try { setVerdict(await api('/api/fraud/check', { method: 'POST', body: { content: content.trim() } })) }
    catch (e) { if (e.fields?.content) form.setFieldError('content', e.fields.content); else notifyError(e) }
    finally { setBusy(false) }
  })
  const meta = verdict && VERDICT[verdict.verdict]
  return (
    <Card>
      <Title order={3} mb={4}>Check a message</Title>
      <Text size="sm" c="dimmed" mb="md">Paste any SMS, WhatsApp message or link you are unsure about.</Text>
      <form onSubmit={submit} noValidate>
        <Textarea placeholder={tr('paste_sms')} autosize minRows={4} maxRows={10} maxLength={LIMITS.longText}
          description={`${form.values.content.length} / ${LIMITS.longText}`} {...form.getInputProps('content')} />
        <Button type="submit" mt="sm" loading={busy} leftSection={<IconShieldCheck size={16} />}>{tr('check_it')}</Button>
      </form>
      {meta && (
        <Alert mt="lg" color={meta.color} variant="light" icon={<meta.icon size={20} />} title={meta.label}>
          <Text size="sm" mb={verdict.signals.length ? 'xs' : 0}>{verdict.advice}</Text>
          {verdict.signals.length > 0 && <List size="sm" spacing={2}>{verdict.signals.map((s, i) => <List.Item key={i}>{s}</List.Item>)}</List>}
        </Alert>
      )}
    </Card>
  )
}

function InboxMessage({ m, tr, onReact, result, busy }) {
  return (
    <Card padding="md" style={m.resolved ? { borderLeft: `3px solid var(--mantine-color-${m.was_fraud ? 'red' : 'teal'}-5)` } : undefined}>
      <Group gap="sm" mb={6} wrap="nowrap">
        <ThemeIcon variant="light" color="gray" size={30} radius="xl"><IconDeviceMobileMessage size={16} /></ThemeIcon>
        <Text fw={600} size="sm">{m.sender}</Text>
      </Group>
      <Text size="sm" mb="sm">{m.body}</Text>
      {!m.resolved ? (
        <Group gap="xs">
          <Button size="xs" color="red" variant="light" leftSection={<IconPointer size={14} />} loading={busy} onClick={() => onReact(m.id, 'clicked')}>{tr('open_link')}</Button>
          <Button size="xs" color="orange" variant="light" leftSection={<IconFlag size={14} />} disabled={busy} onClick={() => onReact(m.id, 'reported')}>{tr('report_scam')}</Button>
          <Button size="xs" variant="default" leftSection={<IconEyeOff size={14} />} disabled={busy} onClick={() => onReact(m.id, 'ignored')}>{tr('ignore')}</Button>
        </Group>
      ) : (
        <Stack gap={4}>
          <Group gap="xs">
            <Badge color={m.was_fraud ? 'red' : 'teal'}>{m.was_fraud ? 'This was a scam' : 'This was genuine'}</Badge>
            {result && <Badge variant="outline" color={result.coins_delta >= 0 ? 'teal' : 'red'}>{signed(result.coins_delta)} coins · {signed(result.xp_delta)} XP</Badge>}
          </Group>
          <Text size="sm" c="dimmed">{m.outcome || result?.outcome}</Text>
        </Stack>
      )}
    </Card>
  )
}

export default function Fraud() {
  const { tr } = useStore()
  const [inbox, setInbox] = useState(null)
  const [results, setResults] = useState({})
  const [busyId, setBusyId] = useState(null)

  const loadInbox = () => api('/api/fraud/inbox').then((r) => setInbox(r.messages)).catch(() => setInbox([]))
  useEffect(() => { loadInbox() }, [])

  const react = async (id, action) => {
    setBusyId(id)
    try {
      const r = await api(`/api/fraud/inbox/${id}/react`, { method: 'POST', body: { action } })
      setResults((s) => ({ ...s, [id]: r }))
      loadInbox()
    } catch (e) { notifyError(e) } finally { setBusyId(null) }
  }

  return (
    <>
      <PageHeader title={tr('fraud_shield')} description="Spot scams before they cost you. Check real messages you receive, and practise on a simulated inbox." />
      <Grid gutter="lg">
        <Grid.Col span={{ base: 12, md: 5 }}><Checker tr={tr} /></Grid.Col>
        <Grid.Col span={{ base: 12, md: 7 }}>
          <Card>
            <Title order={3} mb={4}>{tr('inbox_title')}</Title>
            <Text size="sm" c="dimmed" mb="md">{tr('inbox_hint')}</Text>
            {inbox === null ? null : inbox.length === 0 ? (
              <EmptyState title="Inbox is empty" description="Practice messages appear over time. Check back soon." />
            ) : (
              <Stack gap="sm">
                {inbox.map((m) => <InboxMessage key={m.id} m={m} tr={tr} onReact={react} result={results[m.id]} busy={busyId === m.id} />)}
              </Stack>
            )}
          </Card>
        </Grid.Col>
      </Grid>
    </>
  )
}
