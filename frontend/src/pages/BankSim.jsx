import { Alert, Badge, Button, Card, Group, NumberInput, Progress, SimpleGrid, Stack, Table, Text, TextInput, ThemeIcon, Title, UnstyledButton } from '@mantine/core'
import {
  IconAlertTriangle, IconArrowLeft, IconArrowRight, IconBuildingBank, IconCircleCheck, IconInfoCircle,
  IconPlayerPlay, IconRefresh, IconUserHeart,
} from '@tabler/icons-react'
import { useEffect, useState } from 'react'
import { api } from '../api'
import PageHeader from '../components/PageHeader'
import { LoadingState } from '../components/States'
import { signed, titleCase } from '../lib/format'
import { notifyError } from '../lib/notify'
import { useStore } from '../store'

const MAX_INPUT = 200

function StageInput({ stage, busy, error, onSubmit, tr }) {
  const [value, setValue] = useState('')
  const [local, setLocal] = useState('')
  useEffect(() => { setValue(''); setLocal('') }, [stage.prompt])
  const submit = (e) => {
    e.preventDefault()
    const v = String(value).trim()
    if (!v) return setLocal('Please enter an answer')
    if (stage.numeric && (Number.isNaN(Number(v)) || Number(v) < 0)) return setLocal('Enter a valid positive number')
    setLocal('')
    onSubmit({ value: v })
  }
  const shared = { label: 'Your answer', error: local || error || null, 'data-autofocus': true, autoFocus: true }
  return (
    <form onSubmit={submit} noValidate>
      <Stack gap="sm" maw={420}>
        {stage.numeric
          ? <NumberInput {...shared} value={value} onChange={setValue} min={0} max={1_000_000_000} allowNegative={false} />
          : <TextInput {...shared} value={value} maxLength={MAX_INPUT} onChange={(e) => setValue(e.target.value)} />}
        <Button type="submit" loading={busy} w="fit-content">{tr('submit')}</Button>
      </Stack>
    </form>
  )
}

export default function BankSim() {
  const { tr } = useStore()
  const [flows, setFlows] = useState(null)
  const [session, setSession] = useState(null)
  const [stage, setStage] = useState(null)
  const [feedback, setFeedback] = useState(null)
  const [completed, setCompleted] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const loadFlows = () => api('/api/bank/flows').then((r) => setFlows(r.flows)).catch((e) => { notifyError(e); setFlows([]) })
  useEffect(() => { loadFlows() }, [])

  const start = async (flowId) => {
    setFeedback(null); setCompleted(null); setError('')
    try {
      const r = await api(`/api/bank/${flowId}/start`, { method: 'POST' })
      setSession({ id: r.session_id, flow: flows.find((f) => f.id === flowId) })
      setStage(r.stage)
    } catch (e) { notifyError(e) }
  }

  const respond = async (payload) => {
    if (busy) return
    setBusy(true); setError('')
    try {
      const r = await api(`/api/bank/session/${session.id}/respond`, { method: 'POST', body: payload })
      if (!r.accepted) { setError(r.error); setStage(r.stage); return }
      setFeedback(r.feedback && Object.keys(r.feedback).length ? r.feedback : null)
      if (r.completed) { setCompleted(r.completed); setStage(null); loadFlows() } else setStage(r.stage)
    } catch (e) { notifyError(e) } finally { setBusy(false) }
  }

  const exit = () => { setSession(null); setStage(null); setCompleted(null); setFeedback(null); loadFlows() }
  const back = <Button variant="subtle" color="gray" px={0} mb="sm" leftSection={<IconArrowLeft size={16} />} onClick={exit}>All scenarios</Button>

  if (completed) {
    return (
      <>
        {back}
        <Card maw={760}>
          <Group gap="md" mb="md" wrap="nowrap">
            <ThemeIcon size={48} radius="xl" color="teal"><IconCircleCheck size={28} /></ThemeIcon>
            <div><Title order={2}>{completed.text}</Title>
              <Text c="dimmed" size="sm">{completed.score.correct} of {completed.score.total} decisions correct</Text></div>
          </Group>
          <Group gap="sm" mb="lg">
            <Badge size="lg" color="yellow">{signed(completed.coins_earned)} coins</Badge>
            <Badge size="lg" color="orange">{signed(completed.xp_earned)} XP</Badge>
          </Group>
          <Text fw={600} mb="xs">Documents you received</Text>
          <Table withTableBorder verticalSpacing="sm">
            <Table.Tbody>
              {Object.entries(completed.artifacts).map(([k, v]) => (
                <Table.Tr key={k}><Table.Td c="dimmed" w="40%">{k}</Table.Td><Table.Td fw={500}>{v}</Table.Td></Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
          <Button mt="lg" onClick={exit}>Done</Button>
        </Card>
      </>
    )
  }

  if (stage) {
    const fb = feedback
    return (
      <>
        {back}
        <Card maw={820}>
          <Group justify="space-between" mb={8} wrap="wrap">
            <Text size="sm" fw={600}>{session?.flow?.title}</Text>
            <Group gap="xs">
              {stage.category && <Badge variant="outline">{titleCase(stage.category)}</Badge>}
              <Text size="sm" c="dimmed" className="tabular">Step {stage.progress + 1} of {stage.total}</Text>
            </Group>
          </Group>
          <Progress value={(stage.progress / stage.total) * 100} size="sm" radius="xl" mb="lg" aria-label="Scenario progress" />
          <Stack gap="md">
            {fb && (
              <Alert color={fb.correct ? 'teal' : 'orange'} variant="light"
                icon={fb.correct ? <IconCircleCheck size={18} /> : <IconAlertTriangle size={18} />}
                title={typeof fb.coins_delta === 'number' ? `${fb.correct ? 'Good call' : 'Not quite'}  ·  ${signed(fb.coins_delta)} coins` : undefined}>
                {fb.explanation}
                {fb.escalated_to_mentor && <Group gap={6} mt={6}><IconUserHeart size={16} /><Text size="sm">A mentor has been notified to help you.</Text></Group>}
              </Alert>
            )}
            {stage.mood_note && <Alert color="gray" variant="light" icon={<IconBuildingBank size={18} />}>{stage.mood_note}</Alert>}
            {stage.context_note && <Alert color="blue" variant="light" icon={<IconInfoCircle size={18} />}>{stage.context_note}</Alert>}

            {stage.kind === 'narration' && (
              <>
                <Title order={3}>{stage.speaker}</Title>
                <Text lh={1.7}>{stage.text}</Text>
                <Button w="fit-content" loading={busy} rightSection={<IconArrowRight size={16} />} onClick={() => respond({})}>{tr('next')}</Button>
              </>
            )}
            {stage.kind === 'input' && (
              <>
                <Title order={3}>{stage.prompt}</Title>
                <StageInput stage={stage} busy={busy} error={error} onSubmit={respond} tr={tr} />
              </>
            )}
            {stage.kind === 'choice' && (
              <>
                <Title order={3}>{stage.prompt}</Title>
                <Stack gap="sm">
                  {stage.options.map((o, i) => (
                    <UnstyledButton key={i} className="option-card" disabled={busy} onClick={() => respond({ choice: i })}>
                      <Text size="sm">{o.text}</Text>
                    </UnstyledButton>
                  ))}
                </Stack>
                {error && <Text c="red" size="sm">{error}</Text>}
              </>
            )}
          </Stack>
        </Card>
      </>
    )
  }

  return (
    <>
      <PageHeader title={tr('bank_sim')}
        description="Realistic branch scenarios with staff, documents, compliance checks and the occasional hiccup. Every decision is scored, and mistakes shape your next lessons." />
      {flows === null ? <LoadingState /> : (
        <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }} spacing="lg">
          {flows.map((f) => (
            <Card key={f.id}>
              <Stack gap="sm" h="100%">
                <Group justify="space-between">
                  <ThemeIcon variant="light" size={40} radius="md"><IconBuildingBank size={22} /></ThemeIcon>
                  {f.completed && <Badge color="teal" leftSection={<IconCircleCheck size={12} />}>Completed</Badge>}
                </Group>
                <Title order={3}>{f.title}</Title>
                <Text size="sm" c="dimmed" style={{ flex: 1 }}>{f.description}</Text>
                <Button variant={f.completed ? 'default' : 'filled'} onClick={() => start(f.id)}
                  leftSection={f.completed ? <IconRefresh size={16} /> : <IconPlayerPlay size={16} />}>
                  {f.completed ? 'Practise again' : tr('start')}
                </Button>
              </Stack>
            </Card>
          ))}
        </SimpleGrid>
      )}
    </>
  )
}
