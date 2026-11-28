import { Badge, Button, Card, Group, List, Progress, RingProgress, Stack, Text, Title, UnstyledButton } from '@mantine/core'
import { IconArrowLeft, IconArrowRight, IconClockHour3, IconListCheck, IconMoodSmile } from '@tabler/icons-react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import PageHeader from '../components/PageHeader'
import { ErrorState } from '../components/States'
import { TIER_COLOR, tierLabel } from '../lib/format'
import { useStore } from '../store'

export default function Assessment() {
  const { tr, refreshUser } = useStore()
  const nav = useNavigate()
  const [session, setSession] = useState(null)
  const [idx, setIdx] = useState(0)
  const [answers, setAnswers] = useState([])
  const [result, setResult] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  const start = async () => {
    setErr(''); setBusy(true)
    try {
      const r = await api('/api/assessment/start', { method: 'POST' })
      setSession(r); setIdx(0); setAnswers([])
    } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }

  const choose = (choice) => {
    const next = [...answers]
    next[idx] = choice
    setAnswers(next)
  }

  const submit = async () => {
    setBusy(true); setErr('')
    try {
      const r = await api('/api/assessment/submit', { method: 'POST', body: { session_id: session.session_id, answers } })
      setResult(r)
      await refreshUser()
    } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }

  if (result) {
    return (
      <>
        <PageHeader title="Your starting point" description="Your lessons are now tailored to this level." />
        <Card maw={640}>
          <Group gap="xl" wrap="wrap">
            <RingProgress size={140} thickness={12} roundCaps sections={[{ value: result.score, color: 'brand' }]}
              label={<Text ta="center" fw={700} fz={26} className="tabular">{result.score}%</Text>} />
            <Stack gap={6} style={{ flex: 1, minWidth: 220 }}>
              <Text size="sm" c="dimmed">Knowledge level</Text>
              <Badge size="xl" color={TIER_COLOR[result.tier]} w="fit-content">{tierLabel(result.tier)}</Badge>
              <Text size="sm" mt="xs">{result.recommendation}</Text>
            </Stack>
          </Group>
          <Button mt="lg" rightSection={<IconArrowRight size={16} />} onClick={() => nav('/learn')}>Go to my lessons</Button>
        </Card>
      </>
    )
  }

  if (!session) {
    return (
      <>
        <PageHeader title={tr('take_assessment')} description={tr('assessment_intro')} />
        <Card maw={640}>
          <List spacing="sm" size="sm" mb="lg" center>
            <List.Item icon={<IconListCheck size={18} color="var(--mantine-color-brand-7)" />}>8 short questions chosen for your background</List.Item>
            <List.Item icon={<IconClockHour3 size={18} color="var(--mantine-color-brand-7)" />}>About 3 minutes</List.Item>
            <List.Item icon={<IconMoodSmile size={18} color="var(--mantine-color-brand-7)" />}>No marks or pressure. Honest answers give better lessons.</List.Item>
          </List>
          {err && <ErrorState message={err} />}
          <Button mt={err ? 'md' : 0} size="md" loading={busy} onClick={start} rightSection={<IconArrowRight size={16} />}>{tr('start')}</Button>
        </Card>
      </>
    )
  }

  const q = session.questions[idx]
  const total = session.questions.length
  const last = idx === total - 1
  return (
    <>
      <PageHeader eyebrow={`Question ${idx + 1} of ${total}`} title={tr('take_assessment')} />
      <Card maw={720}>
        <Progress value={((idx + (answers[idx] !== undefined ? 1 : 0)) / total) * 100} size="sm" radius="xl" mb="lg"
          aria-label="Assessment progress" />
        <Title order={3} mb="md" lh={1.4}>{q.text}</Title>
        <Stack gap="sm" role="radiogroup" aria-label={q.text}>
          {q.options.map((o, i) => (
            <UnstyledButton key={i} className="option-card" role="radio" aria-checked={answers[idx] === i}
              data-selected={answers[idx] === i || undefined} onClick={() => choose(i)}>
              <Group gap="sm" wrap="nowrap">
                <Badge variant={answers[idx] === i ? 'filled' : 'default'} radius="xl" w={26} h={26} p={0}>{String.fromCharCode(65 + i)}</Badge>
                <Text size="sm">{o}</Text>
              </Group>
            </UnstyledButton>
          ))}
        </Stack>
        {err && <ErrorState message={err} />}
        <Group justify="space-between" mt="lg">
          <Button variant="default" leftSection={<IconArrowLeft size={16} />} disabled={idx === 0} onClick={() => setIdx(idx - 1)}>
            {tr('back')}
          </Button>
          {last ? (
            <Button loading={busy} disabled={answers.length !== total || answers.some((a) => a === undefined)} onClick={submit}>
              {tr('submit')}
            </Button>
          ) : (
            <Button disabled={answers[idx] === undefined} rightSection={<IconArrowRight size={16} />} onClick={() => setIdx(idx + 1)}>
              {tr('next')}
            </Button>
          )}
        </Group>
      </Card>
    </>
  )
}
