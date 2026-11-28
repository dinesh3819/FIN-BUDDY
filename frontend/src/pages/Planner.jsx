import { Alert, Badge, Button, Card, Group, List, NumberInput, Progress, SimpleGrid, Stack, Text, TextInput, Title } from '@mantine/core'
import { useForm } from '@mantine/form'
import { IconCalendarCheck, IconInfoCircle, IconTargetArrow } from '@tabler/icons-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import PageHeader from '../components/PageHeader'
import { EmptyState, ErrorState, LoadingState } from '../components/States'
import { inr, shortDate, titleCase } from '../lib/format'
import { notifyError, notifySuccess } from '../lib/notify'
import { LIMITS, rules } from '../lib/validation'
import { useStore } from '../store'

const ARCHETYPE_COLOR = { conservative: 'blue', balanced: 'brand', growth: 'grape' }
const MAX_CHECKIN = 10_000_000

function CheckinForm({ planId, tr, onSaved }) {
  const [busy, setBusy] = useState(false)
  const form = useForm({
    initialValues: { amount_saved: '', note: '' },
    validate: { amount_saved: rules.amount(MAX_CHECKIN), note: rules.maxLen('Note', LIMITS.note) },
  })
  const submit = form.onSubmit(async (v) => {
    setBusy(true)
    try {
      await api(`/api/planner/plans/${planId}/checkin`, { method: 'POST', body: { amount_saved: Number(v.amount_saved), note: v.note.trim() } })
      notifySuccess('Check-in saved. +5 XP')
      form.reset(); onSaved()
    } catch (e) {
      if (e.fields) form.setErrors(e.fields)
      notifyError(e)
    } finally { setBusy(false) }
  })
  return (
    <form onSubmit={submit} noValidate>
      <Group align="flex-start" gap="sm" wrap="wrap">
        <NumberInput label={tr('amount_saved')} prefix="₹" min={0} max={MAX_CHECKIN} allowNegative={false} decimalScale={0}
          w={180} {...form.getInputProps('amount_saved')} />
        <TextInput label={tr('note')} placeholder="Optional" maxLength={LIMITS.note} style={{ flex: '1 1 220px' }}
          {...form.getInputProps('note')} />
        <Button type="submit" mt={25} loading={busy} leftSection={<IconCalendarCheck size={16} />}>{tr('checkin')}</Button>
      </Group>
    </form>
  )
}

export default function Planner() {
  const { tr } = useStore()
  const [data, setData] = useState(null)
  const [progress, setProgress] = useState(null)
  const [err, setErr] = useState('')
  const [pending, setPending] = useState(null)

  const load = async () => {
    try {
      // Plans are computed from the financial profile; check it exists before asking for them.
      const profile = await api('/api/profile')
      if (!profile.financial?.income_bracket) { setErr('Complete your financial profile first'); return }
      setData(await api('/api/planner/suggestions'))
      api('/api/planner/progress').then(setProgress).catch(() => {})
    } catch (e) { setErr(e.message) }
  }
  useEffect(() => { load() }, [])

  const act = async (id, action) => {
    setPending(`${id}:${action}`)
    try {
      await api(`/api/planner/plans/${id}/${action}`, { method: 'POST' })
      notifySuccess(action === 'follow' ? 'You are now following this plan.' : 'Plan dismissed.')
      load()
    } catch (e) { notifyError(e) } finally { setPending(null) }
  }

  if (err) {
    const needsProfile = /financial profile/i.test(err)
    return (
      <>
        <PageHeader title={tr('planner')} description="Optional savings plans built from your income and goals." />
        {needsProfile ? (
          <Card><EmptyState icon={IconTargetArrow} title="Add your income and goals first" description="Plans are calculated from your income range, how steady it is, and what you are saving for."
            action={<Button component={Link} to="/settings" mt="sm">Complete my profile</Button>} /></Card>
        ) : <ErrorState message={err} onRetry={() => { setErr(''); load() }} />}
      </>
    )
  }
  if (!data) return <LoadingState label="Building plan options" />

  const following = data.plans.find((p) => p.status === 'following')
  const saved = progress?.total_saved || 0

  return (
    <>
      <PageHeader title={tr('planner')} description={data.optional_notice} />
      <Alert variant="light" color="yellow" icon={<IconInfoCircle size={18} />} mb="lg" title={tr('disclaimer_title')}>
        {data.disclaimer}
      </Alert>

      {following && progress && (
        <Card mb="lg" style={{ borderColor: 'var(--mantine-color-brand-3)' }}>
          <Group justify="space-between" mb="sm" wrap="wrap">
            <div>
              <Text size="xs" c="dimmed" tt="uppercase" fw={600}>{tr('following')}</Text>
              <Title order={3}>{following.title}</Title>
            </div>
            <div style={{ textAlign: 'right' }}>
              <Text size="xs" c="dimmed">Saved so far</Text>
              <Text fz={24} fw={700} className="tabular">{inr(saved)}</Text>
            </div>
          </Group>
          <Progress value={Math.min(100, (saved / Math.max(1, following.monthly_target)) * 100)} size="md" radius="xl" mb={6}
            aria-label="Progress toward monthly target" />
          <Text size="xs" c="dimmed" mb="md">Monthly target {inr(following.monthly_target)}</Text>
          {progress.calendar.length > 0 && (
            <Group gap={8} mb="md">
              {progress.calendar.map((d) => (
                <Badge key={d.date} variant="outline" size="lg" radius="sm" className="tabular">{shortDate(d.date)} · {inr(d.amount_saved)}</Badge>
              ))}
            </Group>
          )}
          <CheckinForm planId={following.id} tr={tr} onSaved={load} />
        </Card>
      )}

      <Title order={2} mb="md">{tr('suggested_plans')}</Title>
      <SimpleGrid cols={{ base: 1, md: 2, lg: 3 }} spacing="lg">
        {data.plans.map((p) => (
          <Card key={p.id} style={p.status === 'following' ? { borderColor: 'var(--mantine-color-brand-4)' } : undefined}>
            <Stack gap="sm" h="100%">
              <Group justify="space-between" wrap="nowrap">
                <Badge color={ARCHETYPE_COLOR[p.archetype] || 'gray'}>{titleCase(p.archetype)}</Badge>
                {p.status === 'following' && <Badge color="brand" variant="filled">{tr('following')}</Badge>}
              </Group>
              <Title order={3}>{p.title}</Title>
              <Group gap={6}><IconTargetArrow size={16} color="var(--mantine-color-dimmed)" /><Text size="sm" c="dimmed">{p.goal}</Text></Group>
              <Text fz={22} fw={700} className="tabular">{inr(p.monthly_target)}<Text span size="sm" c="dimmed" fw={400}> / month</Text></Text>
              <List size="sm" spacing={6} type="ordered" style={{ flex: 1 }}>
                {p.steps.map((s, i) => <List.Item key={i}>{s}</List.Item>)}
              </List>
              {p.status !== 'following' && (
                <Group grow mt="xs">
                  <Button loading={pending === `${p.id}:follow`} onClick={() => act(p.id, 'follow')}>{tr('follow')}</Button>
                  <Button variant="default" loading={pending === `${p.id}:dismiss`} onClick={() => act(p.id, 'dismiss')}>{tr('dismiss')}</Button>
                </Group>
              )}
            </Stack>
          </Card>
        ))}
      </SimpleGrid>
    </>
  )
}
