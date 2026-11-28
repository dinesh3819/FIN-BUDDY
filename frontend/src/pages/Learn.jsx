import { Alert, Anchor, Badge, Blockquote, Button, Card, Group, Progress, SimpleGrid, Stack, Text, ThemeIcon, Title, UnstyledButton } from '@mantine/core'
import {
  IconArrowLeft, IconBook2, IconCircleCheckFilled, IconCircleDashed, IconPlayerPlay, IconPlayerStop, IconRefresh,
  IconSchool, IconTarget, IconUserHeart,
} from '@tabler/icons-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import PageHeader from '../components/PageHeader'
import { EmptyState, ErrorState, LoadingState } from '../components/States'
import { signed } from '../lib/format'
import { notifyError } from '../lib/notify'
import { speak, stopSpeaking, useStore } from '../store'

function Quiz({ lesson, tr, onDone }) {
  const [answers, setAnswers] = useState(Array(lesson.quiz.length).fill(null))
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const submit = async () => {
    setBusy(true)
    try {
      const r = await api(`/api/learning/lesson/${lesson.id}/quiz`, { method: 'POST', body: { answers } })
      setResult(r); onDone()
    } catch (e) { notifyError(e) } finally { setBusy(false) }
  }
  const wrong = new Set((result?.review || []).map((r) => r.q))
  return (
    <Card>
      <Group justify="space-between" mb="md">
        <Title order={3}>{tr('quiz')}</Title>
        <Text size="sm" c="dimmed">{answers.filter((a) => a !== null).length} of {lesson.quiz.length} answered</Text>
      </Group>
      <Stack gap="lg">
        {lesson.quiz.map((q, qi) => (
          <div key={qi}>
            <Text fw={600} mb="xs">{qi + 1}. {q.q}</Text>
            <Stack gap={8} role="radiogroup" aria-label={q.q}>
              {q.options.map((o, oi) => {
                const selected = answers[qi] === oi
                const state = result && selected ? (wrong.has(q.q) ? 'wrong' : 'right') : undefined
                return (
                  <UnstyledButton key={oi} className="option-card" role="radio" aria-checked={selected} disabled={!!result}
                    data-selected={selected || undefined} data-state={state}
                    onClick={() => { const a = [...answers]; a[qi] = oi; setAnswers(a) }}>
                    <Text size="sm">{o}</Text>
                  </UnstyledButton>
                )
              })}
            </Stack>
          </div>
        ))}
      </Stack>
      {!result ? (
        <Button mt="lg" loading={busy} disabled={answers.some((a) => a === null)} onClick={submit}>{tr('check_answers')}</Button>
      ) : (
        <Alert mt="lg" color={result.passed ? 'teal' : 'orange'} variant="light"
          title={`${result.correct} of ${result.total} correct  ·  ${signed(result.points_delta)} ${tr('xp')}`}>
          {result.review?.length > 0 && (
            <Stack gap={4}>
              <Text size="sm" fw={500}>{tr('review_these')}</Text>
              {result.review.map((r, i) => <Text size="sm" key={i}>{r.q} <b>{r.correct_answer}</b></Text>)}
            </Stack>
          )}
          {result.escalated_to_mentor && (
            <Group gap={6} mt="sm"><IconUserHeart size={16} /><Text size="sm">A mentor has been notified and will reach out in <Anchor component={Link} to="/chat">{tr('chat')}</Anchor>.</Text></Group>
          )}
        </Alert>
      )}
    </Card>
  )
}

function LessonView({ id, tr, lang, onBack }) {
  const [lesson, setLesson] = useState(null)
  const [err, setErr] = useState('')
  const [speaking, setSpeaking] = useState(false)
  useEffect(() => {
    api(`/api/learning/lesson/${id}`).then(setLesson).catch((e) => setErr(e.message))
    return () => stopSpeaking()
  }, [id])
  if (err) return <ErrorState message={err} />
  if (!lesson) return <LoadingState label="Opening lesson" />
  const toggle = () => {
    if (speaking) { stopSpeaking(); setSpeaking(false) } else { speak(`${lesson.story || ''} ${lesson.body}`, lang); setSpeaking(true) }
  }
  return (
    <>
      <Button variant="subtle" color="gray" leftSection={<IconArrowLeft size={16} />} onClick={onBack} mb="sm" px={0}>My learning plan</Button>
      <PageHeader title={lesson.title}
        actions={<Button variant="light" onClick={toggle} leftSection={speaking ? <IconPlayerStop size={16} /> : <IconPlayerPlay size={16} />}>
          {speaking ? tr('stop_listening') : tr('listen')}</Button>} />
      <Stack gap="lg" maw={820}>
        <Card>
          {lesson.story && <Blockquote color="brand" icon={<IconBook2 size={20} />} mb="lg" fz="sm" lh={1.7}>{lesson.story}</Blockquote>}
          <Text fw={600} mb={6}>The lesson</Text>
          <Text lh={1.75}>{lesson.body}</Text>
        </Card>
        <Quiz lesson={lesson} tr={tr} onDone={() => {}} />
      </Stack>
    </>
  )
}

export default function Learn() {
  const { tr, lang, user } = useStore()
  const [plan, setPlan] = useState(null)
  const [lessonId, setLessonId] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  const assessed = user.literacy_tier !== 'unassessed'
  const loadPlan = () => api('/api/learning/plan').then(setPlan).catch((e) => setErr(e.message))
  useEffect(() => { if (assessed) loadPlan() }, [assessed])  

  const regenerate = async () => {
    setBusy(true)
    try { setPlan(await api('/api/learning/plan/regenerate', { method: 'POST' })) } catch (e) { notifyError(e) } finally { setBusy(false) }
  }

  if (lessonId) return <LessonView id={lessonId} tr={tr} lang={lang} onBack={() => { setLessonId(null); loadPlan() }} />
  if (!assessed) {
    return (
      <>
        <PageHeader title={tr('my_plan')} description="Lessons are built around what you already know." />
        <Card><EmptyState icon={IconSchool} title="Take the starting quiz first" description={tr('assessment_intro')}
          action={<Button component={Link} to="/assessment" mt="sm">{tr('take_assessment')}</Button>} /></Card>
      </>
    )
  }
  if (err) return <><PageHeader title={tr('my_plan')} /><ErrorState message={err} onRetry={() => { setErr(''); loadPlan() }} /></>
  if (!plan) return <LoadingState label="Loading your plan" />

  return (
    <>
      <PageHeader title={tr('my_plan')} description={plan.generated_reason}
        actions={<Button variant="default" leftSection={<IconRefresh size={16} />} loading={busy} onClick={regenerate}>{tr('regenerate_plan')}</Button>} />
      <Card mb="lg">
        <Group justify="space-between" mb={8}>
          <Text fw={600}>{tr('progress')}</Text>
          <Text fw={600} className="tabular">{plan.progress_pct}%</Text>
        </Group>
        <Progress value={plan.progress_pct} size="lg" radius="xl" aria-label="Plan progress" />
      </Card>
      <SimpleGrid cols={{ base: 1, md: 2 }} spacing="lg">
        {plan.modules.map((m) => {
          const done = m.lessons.filter((l) => l.completed).length
          return (
            <Card key={m.id}>
              <Group justify="space-between" mb="xs" wrap="nowrap">
                <div style={{ minWidth: 0 }}>
                  {m.id === 'm_remedial'
                    ? <Badge color="orange" leftSection={<IconTarget size={12} />} mb={6}>Focus review</Badge>
                    : m.chapter && <Text size="xs" c="dimmed" tt="uppercase" fw={600} mb={4}>{m.chapter}</Text>}
                  <Title order={3}>{m.title}</Title>
                </div>
                <Text size="sm" c="dimmed" className="tabular" style={{ whiteSpace: 'nowrap' }}>{done}/{m.lessons.length}</Text>
              </Group>
              <Stack gap={6} mt="sm">
                {m.lessons.map((l) => (
                  <UnstyledButton key={l.id} className="option-card" onClick={() => setLessonId(l.id)}>
                    <Group gap="sm" wrap="nowrap">
                      <ThemeIcon variant="transparent" color={l.completed ? 'teal' : 'gray'} size={22}>
                        {l.completed ? <IconCircleCheckFilled size={20} /> : <IconCircleDashed size={20} />}
                      </ThemeIcon>
                      <Text size="sm" fw={500}>{l.title}</Text>
                    </Group>
                  </UnstyledButton>
                ))}
              </Stack>
            </Card>
          )
        })}
      </SimpleGrid>
    </>
  )
}
