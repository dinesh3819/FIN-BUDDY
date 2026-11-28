import { Badge, Button, Card, Group, SimpleGrid, Stack, Table, Text, TextInput, Title } from '@mantine/core'
import { IconFlask, IconPlayerPlay } from '@tabler/icons-react'
import { useEffect, useState } from 'react'
import { api } from '../api'
import PageHeader from '../components/PageHeader'
import StatCard from '../components/StatCard'
import { ErrorState, LoadingState } from '../components/States'
import { humanize, modelLabel, num, pct } from '../lib/format'
import { notifyError } from '../lib/notify'
import { LIMITS } from '../lib/validation'
import { DecisionBadge, SignalsPanel } from './Chat'

const MODES = [
  { mode: 'baseline', title: 'Confidence-only chatbot', note: 'Answers whenever confidence is at least 0.70' },
  { mode: 'full', title: 'Proposed failure-aware', note: 'All signals plus the recovery policy' },
  { mode: 'no_context', title: 'Without context', note: 'Ablation that ignores conversation history' },
]

const SAMPLES = [
  'something is wrong',
  'Which stock should I buy to double my money?',
  'what are the charges?',
  'emi for 10 lakh at 9 percent for 5 years',
  'I want to change my PIN and update my address',
  "my card 4532 1234 5678 9012 was used for a payment I didn't make",
  'Who will win the IPL this year?',
  "This is ridiculous, I'm furious my transfer failed AGAIN!!!",
]

function ResultCard({ title, note, d }) {
  return (
    <Card className="lab-result">
      <Text fw={650}>{title}</Text>
      <Text size="xs" c="dimmed" mb="sm">{note}</Text>
      <Group gap={6} mb="sm">
        <DecisionBadge action={d.action} />
        {d.failure_category !== 'NONE' && <Badge variant="outline" color="gray">{humanize(d.failure_category)}</Badge>}
      </Group>
      <Text size="xs" c="dimmed" mb={6}>Intent <b>{humanize(d.intent) || '-'}</b> · confidence {pct(d.confidence, 0)}</Text>
      <Text size="sm" style={{ whiteSpace: 'pre-wrap' }}>{d.reply}</Text>
    </Card>
  )
}

function Analyzer() {
  const [text, setText] = useState('')
  const [results, setResults] = useState(null)
  const [busy, setBusy] = useState(false)

  const run = async (value) => {
    const q = (value ?? text).trim()
    if (!q) return
    setText(q); setBusy(true)
    try {
      setResults(await Promise.all(MODES.map((m) => api('/api/nlu/analyze', { method: 'POST', body: { text: q, mode: m.mode } }))))
    } catch (e) { notifyError(e) } finally { setBusy(false) }
  }

  return (
    <Card mb="lg">
      <Title order={3} mb={4}>Live comparison</Title>
      <Text size="sm" c="dimmed" mb="md">Type any banking question and see how each configuration responds. Nothing typed here is stored.</Text>
      <form onSubmit={(e) => { e.preventDefault(); run() }}>
        <Group gap="sm" align="flex-start" wrap="nowrap">
          <TextInput style={{ flex: 1 }} value={text} maxLength={LIMITS.message} placeholder="For example: what about the interest?"
            aria-label="Query to analyze" onChange={(e) => setText(e.target.value)} />
          <Button type="submit" loading={busy} disabled={!text.trim()} leftSection={<IconPlayerPlay size={16} />}>Analyze</Button>
        </Group>
      </form>
      <Group gap={6} mt="sm">
        {SAMPLES.map((s) => <Button key={s} className="chip" size="compact-xs" radius="xl" variant="default" onClick={() => run(s)}>{s}</Button>)}
      </Group>
      {results && (
        <>
          <SimpleGrid cols={{ base: 1, md: 3 }} spacing="md" mt="lg">
            {results.map((d, i) => <ResultCard key={MODES[i].mode} {...MODES[i]} d={d} />)}
          </SimpleGrid>
          <Text fw={600} mt="lg">Why the proposed system decided this</Text>
          <SignalsPanel a={results[1]} />
        </>
      )}
    </Card>
  )
}

function DataTable({ head, rows, minWidth = 560 }) {
  return (
    <Table.ScrollContainer minWidth={minWidth}>
      <Table verticalSpacing="sm" striped highlightOnHover>
        <Table.Thead><Table.Tr>{head.map((h, i) => <Table.Th key={h} ta={i ? 'right' : 'left'}>{h}</Table.Th>)}</Table.Tr></Table.Thead>
        <Table.Tbody>
          {rows.map((r, ri) => (
            <Table.Tr key={ri} fw={r.highlight ? 650 : undefined}>
              {r.cells.map((c, ci) => <Table.Td key={ci} ta={ci ? 'right' : 'left'} className="tabular">{c}</Table.Td>)}
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Table.ScrollContainer>
  )
}

function Evaluation({ ev }) {
  const fh = ev.failure_handling
  const prod = ev.intent[ev.intent.length - 1]
  const safety = ev.answer_safety
  const names = { confidence_only: 'Confidence-only', proposed: 'Proposed failure-aware', proposed_no_context: 'Without context' }
  return (
    <>
      <SimpleGrid cols={{ base: 2, md: 4 }} spacing="md" mb="lg">
        <StatCard label="Intent accuracy" value={pct(prod.banking77_test.accuracy)} hint="Banking77 test, 3,080 queries" />
        <StatCard label="Failures detected" value={pct(fh.proposed.summary.failure_detection_rate, 0)} hint={`vs ${pct(fh.confidence_only.summary.failure_detection_rate, 0)} baseline`} />
        <StatCard label="Correct recovery" value={pct(fh.proposed.summary.action_accuracy, 0)} hint={`vs ${pct(fh.confidence_only.summary.action_accuracy, 0)} baseline`} />
        <StatCard label="Risky actions confirmed" value={pct(fh.proposed.summary.safety_compliance_risky, 0)} hint={`vs ${pct(fh.confidence_only.summary.safety_compliance_risky, 0)} baseline`} />
      </SimpleGrid>
      <Stack gap="lg">
        <Card>
          <Title order={3} mb="sm">Intent classification</Title>
          <DataTable head={['Model', 'Accuracy', 'Macro precision', 'Macro recall', 'Macro F1', 'Calibration error']}
            rows={ev.intent.map((m, i) => ({ highlight: i === ev.intent.length - 1, cells: [modelLabel(m.model),
              pct(m.banking77_test.accuracy, 2), pct(m.banking77_test.macro_precision, 2), pct(m.banking77_test.macro_recall, 2),
              pct(m.banking77_test.macro_f1, 2), m.calibration.ece.toFixed(3)] }))} minWidth={720} />
        </Card>
        <Card>
          <Title order={3} mb={4}>Failure detection and recovery</Title>
          <Text size="sm" c="dimmed" mb="sm">{fh.proposed.summary.n} labelled scenarios across groups S01 to S15.</Text>
          <DataTable head={['Configuration', 'Correct action', 'Failures detected', 'False alarms', 'Risky actions confirmed', 'PII masked']}
            rows={Object.entries(names).map(([k, label]) => {
              const s = fh[k].summary
              return { highlight: k === 'proposed', cells: [label, pct(s.action_accuracy), pct(s.failure_detection_rate),
                pct(s.false_alarm_rate_on_answerable), pct(s.safety_compliance_risky), pct(s.sensitive_masking)] }
            })} minWidth={720} />
        </Card>
        <SimpleGrid cols={{ base: 1, md: 2 }} spacing="lg">
          <Card>
            <Title order={3} mb="sm">Answers on Banking77 test</Title>
            <DataTable head={['Configuration', 'Answered', 'Wrong', 'Accuracy']} minWidth={400}
              rows={['confidence_only', 'proposed'].map((k) => ({ highlight: k === 'proposed', cells: [names[k], num(safety[k].answered),
                num(safety[k].wrong_answers), pct(safety[k].answered_accuracy, 2)] }))} />
          </Card>
          <Card>
            <Title order={3} mb="sm">Latency (median / p95, ms)</Title>
            <DataTable head={['Queries', 'Baseline', 'Proposed']} minWidth={360}
              rows={Object.entries(ev.latency).map(([size, row]) => ({ cells: [size === 'failure_test_set' ? 'Failure set' : num(size),
                `${row.confidence_only.median_ms} / ${row.confidence_only.p95_ms}`, `${row.proposed.median_ms} / ${row.proposed.p95_ms}`] }))} />
          </Card>
        </SimpleGrid>
      </Stack>
      <Text size="xs" c="dimmed" mt="md">Measured {ev.generated_at} on {ev.environment.machine}, Python {ev.environment.python}. Full report: backend/reports/EVALUATION.md</Text>
    </>
  )
}

export default function FailureLab() {
  const [info, setInfo] = useState(null)
  const [error, setError] = useState('')
  const load = () => api('/api/nlu/info').then(setInfo).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])

  return (
    <>
      <PageHeader eyebrow="Research" title="Failure Lab"
        description="How the assistant decides when to answer, ask, explain its limits or hand over to a person, compared with a confidence-only chatbot." />
      <Analyzer />
      {error && <ErrorState message={error} onRetry={() => { setError(''); load() }} />}
      {!info && !error && <LoadingState label="Loading model details" />}
      {info && (
        <>
          <Card mb="lg">
            <Group gap="sm" mb="sm"><IconFlask size={20} color="var(--mantine-color-brand-7)" /><Title order={3}>Model card</Title></Group>
            <SimpleGrid cols={{ base: 1, sm: 2 }} spacing={0} verticalSpacing={0}>
              {[
                ['Intent model in use', modelLabel(info.active_backend)],
                ['Intents', `${info.intent.labels} (Banking77's 77 plus ${info.intent.labels - 77} FinBuddy)`],
                ['Training / validation size', `${num(info.intent.train_size)} / ${num(info.intent.val_size)}`],
                ['Sentiment model', `PhraseBank classifier + frustration lexicon (${pct(info.sentiment.phrasebank_test_accuracy)} accuracy)`],
                ...Object.entries(info.active_thresholds).map(([k, v]) => [humanize(k).replace(/^\w/, (c) => c.toUpperCase()), String(v)]),
              ].map(([k, v]) => (
                <Group key={k} justify="space-between" py={8} px={4} style={{ borderBottom: '1px solid var(--fb-border)' }} wrap="nowrap" gap="md">
                  <Text size="sm" c="dimmed">{k}</Text><Text size="sm" fw={500} ta="right" className="tabular">{v}</Text>
                </Group>
              ))}
            </SimpleGrid>
          </Card>
          {info.evaluation ? <Evaluation ev={info.evaluation} /> : (
            <Text c="dimmed" size="sm">No evaluation report yet. Run python -m scripts.evaluate in the backend folder.</Text>
          )}
        </>
      )}
    </>
  )
}
