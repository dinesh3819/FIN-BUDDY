import { Badge, Button, Card, Grid, Group, NumberInput, Select, SimpleGrid, Stack, Switch, Text, TextInput, Title, UnstyledButton } from '@mantine/core'
import { useForm } from '@mantine/form'
import { IconCheck, IconDeviceFloppy } from '@tabler/icons-react'
import { useEffect, useState } from 'react'
import { api } from '../api'
import PageHeader from '../components/PageHeader'
import { LoadingState } from '../components/States'
import { LANGUAGES } from '../i18n'
import { notifyError, notifySuccess } from '../lib/notify'
import { rules } from '../lib/validation'
import { useStore } from '../store'

const INCOME_BRACKETS = [
  { value: '<10k', label: 'Under ₹10,000' }, { value: '10k-30k', label: '₹10,000 to ₹30,000' },
  { value: '30k-60k', label: '₹30,000 to ₹60,000' }, { value: '60k-100k', label: '₹60,000 to ₹1,00,000' },
  { value: '>100k', label: 'Over ₹1,00,000' },
]
const GENDERS = [{ value: 'female', label: 'Female' }, { value: 'male', label: 'Male' }, { value: 'other', label: 'Other' },
  { value: 'prefer_not_to_say', label: 'Prefer not to say' }]

function Section({ title, description, children }) {
  return (
    <Card>
      <Grid gutter="lg">
        <Grid.Col span={{ base: 12, md: 4 }}>
          <Title order={3}>{title}</Title>
          {description && <Text size="sm" c="dimmed" mt={4}>{description}</Text>}
        </Grid.Col>
        <Grid.Col span={{ base: 12, md: 8 }}>{children}</Grid.Col>
      </Grid>
    </Card>
  )
}

function applyServerErrors(form, e) {
  if (e.fields && Object.keys(e.fields).length) form.setErrors(e.fields)
  notifyError(e, 'Not saved')
}

export default function Settings() {
  const { tr, setLanguage, refreshUser, lang, user } = useStore()
  const [loaded, setLoaded] = useState(false)
  const [consent, setConsent] = useState(false)
  const [saving, setSaving] = useState(null)

  const personal = useForm({
    validateInputOnBlur: true,
    initialValues: { name: user.name, age: user.age, gender: user.gender || '' },
    validate: { name: rules.name, age: rules.age },
  })
  const money = useForm({
    validateInputOnBlur: true,
    initialValues: { profession: '', income_bracket: '', income_stability: '', goal: '', horizon_years: 5 },
    validate: (v) => ({
      profession: rules.maxLen('Profession', 120)(v.profession),
      income_bracket: rules.required('Monthly income')(v.income_bracket),
      income_stability: rules.required('Income pattern')(v.income_stability),
      goal: rules.goal(v.goal), horizon_years: v.goal ? rules.years(v.horizon_years) : null,
    }),
  })

  useEffect(() => {
    Promise.all([api('/api/profile'), api('/api/profile/consents')]).then(([p, c]) => {
      const f = p.financial || {}
      const g = f.goals?.[0] || {}
      money.setInitialValues({ profession: f.profession || '', income_bracket: f.income_bracket || '',
        income_stability: f.income_stability || '', goal: g.goal || '', horizon_years: g.horizon_years || 5 })
      money.reset()
      setConsent(!!c.consents.find((x) => x.consent_type === 'ngo_share')?.granted)
      setLoaded(true)
    }).catch((e) => { notifyError(e); setLoaded(true) })
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const savePersonal = personal.onSubmit(async (v) => {
    setSaving('personal')
    try {
      await api('/api/profile/basic', { method: 'PUT', body: { name: v.name.trim(), age: Number(v.age), gender: v.gender || '' } })
      await refreshUser(); personal.resetDirty(); notifySuccess('Personal details saved')
    } catch (e) { applyServerErrors(personal, e) } finally { setSaving(null) }
  })
  const saveMoney = money.onSubmit(async (v) => {
    setSaving('money')
    try {
      const r = await api('/api/profile/financial', { method: 'PUT', body: {
        profession: v.profession.trim(), income_bracket: v.income_bracket, income_stability: v.income_stability,
        goals: v.goal.trim() ? [{ goal: v.goal.trim(), horizon_years: Number(v.horizon_years) }] : [] } })
      money.resetDirty(); refreshUser()
      notifySuccess(r.adaptation_triggered ? tr('adaptation_note') : 'Saved', 'Profile updated')
    } catch (e) { applyServerErrors(money, e) } finally { setSaving(null) }
  })
  const toggleConsent = async (next) => {
    setConsent(next)
    try {
      await api('/api/profile/consent', { method: 'POST', body: { consent_type: 'ngo_share', granted: next } })
      notifySuccess(next ? 'Mentors can now reach out if you get stuck.' : 'Mentor sharing switched off. Your data stays private.')
    } catch (e) { setConsent(!next); notifyError(e) }
  }

  if (!loaded) return <LoadingState />

  return (
    <>
      <PageHeader title={tr('settings')} description="Manage your details, language and privacy." />
      <Stack gap="lg">
        <Section title={tr('change_language')} description="Lessons, menus and spoken audio use this language.">
          <SimpleGrid cols={{ base: 2, sm: 3 }} spacing="sm">
            {LANGUAGES.map((l) => (
              <UnstyledButton key={l.code} className="lang-option" data-active={l.code === lang || undefined}
                aria-pressed={l.code === lang} onClick={() => setLanguage(l.code).catch(notifyError)}>
                <Group justify="space-between" wrap="nowrap"><Text fw={500}>{l.label}</Text>{l.code === lang && <IconCheck size={16} color="var(--mantine-color-brand-7)" />}</Group>
              </UnstyledButton>
            ))}
          </SimpleGrid>
        </Section>

        <Section title="Personal details" description={`Signed in as @${user.username}`}>
          <form onSubmit={savePersonal} noValidate>
            <Stack gap="sm">
              <TextInput label={tr('name')} maxLength={80} withAsterisk {...personal.getInputProps('name')} />
              <Group grow align="flex-start">
                <NumberInput label={tr('age')} min={18} max={100} allowDecimal={false} withAsterisk {...personal.getInputProps('age')} />
                <Select label={tr('gender')} placeholder="Optional" clearable allowDeselect data={GENDERS} {...personal.getInputProps('gender')} />
              </Group>
              <Button type="submit" w="fit-content" leftSection={<IconDeviceFloppy size={16} />} loading={saving === 'personal'}
                disabled={!personal.isDirty()}>{tr('save')}</Button>
            </Stack>
          </form>
        </Section>

        <Section title={tr('financial_settings')} description={tr('adaptation_note')}>
          <form onSubmit={saveMoney} noValidate>
            <Stack gap="sm">
              <TextInput label={tr('profession')} maxLength={120} {...money.getInputProps('profession')} />
              <Group grow align="flex-start">
                <Select label={tr('income')} withAsterisk data={INCOME_BRACKETS} {...money.getInputProps('income_bracket')} />
                <Select label={tr('income_stability')} withAsterisk {...money.getInputProps('income_stability')}
                  data={[{ value: 'stable', label: tr('stable') }, { value: 'seasonal', label: tr('seasonal') }, { value: 'irregular', label: tr('irregular') }]} />
              </Group>
              <Group grow align="flex-start">
                <TextInput label={tr('goal_q')} maxLength={160} {...money.getInputProps('goal')} />
                <NumberInput label={tr('goal_horizon')} min={1} max={40} allowDecimal={false} maw={160}
                  disabled={!money.values.goal.trim()} {...money.getInputProps('horizon_years')} />
              </Group>
              <Button type="submit" w="fit-content" leftSection={<IconDeviceFloppy size={16} />} loading={saving === 'money'}
                disabled={!money.isDirty()}>{tr('save')}</Button>
            </Stack>
          </form>
        </Section>

        <Section title={tr('consent_setting')} description="You can change this at any time. Switching it off removes you from mentor queues immediately.">
          <Stack gap="sm">
            <Text size="sm">{tr('ngo_consent_text')}</Text>
            <Group gap="sm">
              <Switch size="md" checked={consent} onChange={(e) => toggleConsent(e.currentTarget.checked)} label="Share my progress with a certified mentor" />
              <Badge color={consent ? 'brand' : 'gray'}>{consent ? 'On' : 'Off'}</Badge>
            </Group>
          </Stack>
        </Section>
      </Stack>
    </>
  )
}
