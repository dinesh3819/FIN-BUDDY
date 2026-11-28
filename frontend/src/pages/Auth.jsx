import {
  Alert, Anchor, Box, Button, Group, NumberInput, PasswordInput, Progress, Select, SimpleGrid, Stack, Stepper,
  Text, TextInput, ThemeIcon, Title, UnstyledButton,
} from '@mantine/core'
import { useForm } from '@mantine/form'
import { useMediaQuery } from '@mantine/hooks'
import { IconAlertCircle, IconCheck, IconHeartHandshake, IconLock, IconSchool, IconShieldCheck } from '@tabler/icons-react'
import { useState } from 'react'
import { api } from '../api'
import Logo from '../components/Logo'
import { LANGUAGES, t } from '../i18n'
import { passwordStrength, rules } from '../lib/validation'
import { useStore } from '../store'

const INCOME_BRACKETS = [
  { value: '<10k', label: 'Under ₹10,000' }, { value: '10k-30k', label: '₹10,000 to ₹30,000' },
  { value: '30k-60k', label: '₹30,000 to ₹60,000' }, { value: '60k-100k', label: '₹60,000 to ₹1,00,000' },
  { value: '>100k', label: 'Over ₹1,00,000' },
]
const STEP_FIELDS = [[], ['name', 'email', 'username', 'password', 'age', 'gender'],
  ['profession', 'income_bracket', 'income_stability', 'goal', 'horizon'], []]

function BrandPanel() {
  const points = [
    [IconSchool, 'Learn at your own pace', 'Lessons matched to what you already know, in your language.'],
    [IconShieldCheck, 'Practise safely', 'Bank visits, scam messages and market swings, all simulated.'],
    [IconHeartHandshake, 'Never stuck alone', 'If you keep getting stuck, a certified mentor can step in.'],
  ]
  return (
    <div className="auth-brand">
      <Logo size={36} withText={false} />
      <Stack gap="xl" maw={440}>
        <Title order={1} c="white" fz={34} lh={1.2}>Confidence with money starts with understanding it.</Title>
        <Stack gap="lg">
          {points.map(([Icon, title, text]) => (
            <Group key={title} align="flex-start" wrap="nowrap" gap="md">
              <ThemeIcon size={38} radius="md" color="white" variant="white" c="brand.8"><Icon size={20} /></ThemeIcon>
              <div><Text fw={600} c="white">{title}</Text><Text size="sm" c="brand.1">{text}</Text></div>
            </Group>
          ))}
        </Stack>
      </Stack>
      <Text size="xs" c="brand.2">An educational platform. FinBuddy never asks for real bank details.</Text>
    </div>
  )
}

function LoginForm({ tr, onSwitch }) {
  const { login } = useStore()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const form = useForm({
    initialValues: { username: '', password: '' },
    validate: { username: rules.required('Username or email'), password: rules.required('Password') },
  })
  const submit = form.onSubmit(async (v) => {
    setBusy(true); setError('')
    try { await login(v.username.trim(), v.password) } catch (e) { setError(e.message) } finally { setBusy(false) }
  })
  return (
    <form onSubmit={submit} noValidate>
      <Stack gap="md">
        <div>
          <Title order={2}>{tr('login')}</Title>
          <Text c="dimmed" size="sm" mt={4}>Welcome back. Continue where you left off.</Text>
        </div>
        <TextInput label={`${tr('username')} or ${tr('email').toLowerCase()}`} autoComplete="username"
          maxLength={255} data-autofocus {...form.getInputProps('username')} />
        <PasswordInput label={tr('password')} autoComplete="current-password" maxLength={128}
          {...form.getInputProps('password')} />
        {error && <Alert color="red" variant="light" icon={<IconAlertCircle size={18} />}>{error}</Alert>}
        <Button type="submit" size="md" loading={busy} fullWidth leftSection={<IconLock size={16} />}>{tr('login')}</Button>
        <Text size="sm" c="dimmed" ta="center">
          New to FinBuddy? <Anchor component="button" type="button" onClick={onSwitch} fw={600}>{tr('signup')}</Anchor>
        </Text>
      </Stack>
    </form>
  )
}

function SignupForm({ onSwitch }) {
  const { signup } = useStore()
  const [lang, setLang] = useState(localStorage.getItem('finbuddy_lang') || 'en')
  const tr = (k) => t(lang, k)
  const [step, setStep] = useState(0)
  const compact = useMediaQuery('(max-width: 30em)')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const form = useForm({
    validateInputOnBlur: true,
    initialValues: {
      name: '', email: '', username: '', password: '', age: '', gender: '',
      profession: '', income_bracket: '', income_stability: '', goal: '', horizon: 5,
    },
    validate: (v) => {
      if (step === 1) {
        return { name: rules.name(v.name), email: rules.email(v.email), username: rules.username(v.username),
          password: rules.password(v.password), age: rules.age(v.age) }
      }
      if (step === 2) {
        return { profession: rules.maxLen('Profession', 120)(v.profession),
          income_bracket: rules.required('Monthly income')(v.income_bracket),
          income_stability: rules.required('Income pattern')(v.income_stability),
          goal: rules.goal(v.goal), horizon: v.goal ? rules.years(v.horizon) : null }
      }
      return {}
    },
  })
  const strength = passwordStrength(form.values.password)
  const next = () => { if (!form.validate().hasErrors) setStep((s) => s + 1) }

  const finish = async (consent) => {
    setBusy(true); setError('')
    const v = form.values
    try {
      await signup({ email: v.email.trim(), username: v.username.trim(), password: v.password, name: v.name.trim(),
        gender: v.gender, age: Number(v.age), language: lang, ngo_consent: consent })
      await api('/api/profile/financial', {
        method: 'PUT',
        body: { profession: v.profession.trim(), income_bracket: v.income_bracket, income_stability: v.income_stability,
          goals: v.goal.trim() ? [{ goal: v.goal.trim(), horizon_years: Number(v.horizon) }] : [] },
      })
      window.location.href = '/assessment'
    } catch (e) {
      setError(e.message)
      if (e.fields && Object.keys(e.fields).length) {
        form.setErrors(e.fields)
        const target = STEP_FIELDS.findIndex((fs) => fs.some((f) => f in e.fields))
        if (target >= 0) setStep(target)
      }
    } finally { setBusy(false) }
  }

  return (
    <Stack gap="lg">
      <div>
        <Title order={2}>{tr('signup')}</Title>
        <Text c="dimmed" size="sm" mt={4}>Takes about two minutes. Your details stay private.</Text>
      </div>
      <Stepper active={step} size="xs" allowNextStepsSelect={false} onStepClick={setStep}
        styles={{ stepBody: { display: compact ? 'none' : undefined }, separator: { marginInline: compact ? 6 : undefined } }}>
        <Stepper.Step label="Language" />
        <Stepper.Step label="Account" />
        <Stepper.Step label="About you" />
        <Stepper.Step label="Support" />
      </Stepper>

      {step === 0 && (
        <Stack gap="md">
          <Text fw={600}>{tr('choose_language')}</Text>
          <SimpleGrid cols={{ base: 2, xs: 3 }} spacing="sm">
            {LANGUAGES.map((l) => (
              <UnstyledButton key={l.code} onClick={() => { setLang(l.code); localStorage.setItem('finbuddy_lang', l.code) }}
                aria-pressed={lang === l.code} className="lang-option" data-active={lang === l.code || undefined}>
                <Group justify="space-between" wrap="nowrap">
                  <Text fw={500}>{l.label}</Text>
                  {lang === l.code && <IconCheck size={16} color="var(--mantine-color-brand-7)" />}
                </Group>
              </UnstyledButton>
            ))}
          </SimpleGrid>
          <Button size="md" onClick={() => setStep(1)}>{tr('next')}</Button>
        </Stack>
      )}

      {step === 1 && (
        <Stack gap="sm">
          <TextInput label={tr('name')} autoComplete="name" maxLength={80} withAsterisk {...form.getInputProps('name')} />
          <TextInput label={tr('email')} type="email" autoComplete="email" maxLength={254} withAsterisk {...form.getInputProps('email')} />
          <TextInput label={tr('username')} autoComplete="username" maxLength={32} withAsterisk
            description="Letters, numbers, dots, dashes or underscores" {...form.getInputProps('username')} />
          <div>
            <PasswordInput label={tr('password')} autoComplete="new-password" maxLength={128} withAsterisk
              description={tr('password_hint')} {...form.getInputProps('password')} />
            {form.values.password && (
              <Progress mt={6} size={4} value={(strength / 4) * 100} aria-label="Password strength"
                color={strength <= 1 ? 'red' : strength === 2 ? 'yellow' : 'brand'} />
            )}
          </div>
          <Group grow align="flex-start">
            <NumberInput label={tr('age')} min={18} max={100} allowDecimal={false} withAsterisk thousandSeparator={false}
              {...form.getInputProps('age')} />
            <Select label={tr('gender')} placeholder="Optional" clearable allowDeselect
              data={[{ value: 'female', label: 'Female' }, { value: 'male', label: 'Male' }, { value: 'other', label: 'Other' },
                { value: 'prefer_not_to_say', label: 'Prefer not to say' }]} {...form.getInputProps('gender')} />
          </Group>
          <Group justify="space-between" mt="xs">
            <Button variant="default" onClick={() => setStep(0)}>{tr('back')}</Button>
            <Button onClick={next}>{tr('next')}</Button>
          </Group>
        </Stack>
      )}

      {step === 2 && (
        <Stack gap="sm">
          <TextInput label={tr('profession')} placeholder="For example: tailor, farmer, student" maxLength={120}
            {...form.getInputProps('profession')} />
          <Select label={tr('income')} placeholder="Choose a range" withAsterisk data={INCOME_BRACKETS}
            {...form.getInputProps('income_bracket')} />
          <Select label={tr('income_stability')} placeholder="Choose one" withAsterisk
            data={[{ value: 'stable', label: tr('stable') }, { value: 'seasonal', label: tr('seasonal') },
              { value: 'irregular', label: tr('irregular') }]} {...form.getInputProps('income_stability')} />
          <Group grow align="flex-start">
            <TextInput label={tr('goal_q')} placeholder="For example: my child's education" maxLength={160}
              {...form.getInputProps('goal')} />
            <NumberInput label={tr('goal_horizon')} min={1} max={40} allowDecimal={false} maw={140}
              disabled={!form.values.goal.trim()} {...form.getInputProps('horizon')} />
          </Group>
          <Group justify="space-between" mt="xs">
            <Button variant="default" onClick={() => setStep(1)}>{tr('back')}</Button>
            <Button onClick={next}>{tr('next')}</Button>
          </Group>
        </Stack>
      )}

      {step === 3 && (
        <Stack gap="md">
          <Box p="md" style={{ border: '1px solid var(--fb-border)', borderRadius: 12, background: 'var(--fb-surface)' }}>
            <Group gap="sm" mb={6}><IconHeartHandshake size={20} color="var(--mantine-color-brand-7)" /><Text fw={600}>{tr('ngo_consent_title')}</Text></Group>
            <Text size="sm" c="dimmed">{tr('ngo_consent_text')}</Text>
          </Box>
          {error && <Alert color="red" variant="light" icon={<IconAlertCircle size={18} />}>{error}</Alert>}
          <Button size="md" loading={busy} onClick={() => finish(true)}>{tr('yes_connect')}</Button>
          <Button size="md" variant="default" disabled={busy} onClick={() => finish(false)}>{tr('no_thanks')}</Button>
          <Button variant="subtle" color="gray" onClick={() => setStep(2)}>{tr('back')}</Button>
        </Stack>
      )}

      <Text size="sm" c="dimmed" ta="center">
        Already have an account? <Anchor component="button" type="button" onClick={onSwitch} fw={600}>{tr('login')}</Anchor>
      </Text>
    </Stack>
  )
}

export default function Auth() {
  const [mode, setMode] = useState('login')
  const lang = localStorage.getItem('finbuddy_lang') || 'en'
  const tr = (k) => t(lang, k)
  return (
    <div className="auth-grid">
      <BrandPanel />
      <div className="auth-form">
        <Box w="100%" maw={440}>
          <Box mb="xl"><Logo size={32} /></Box>
          {mode === 'login'
            ? <LoginForm tr={tr} onSwitch={() => setMode('signup')} />
            : <SignupForm onSwitch={() => setMode('login')} />}
        </Box>
      </div>
    </div>
  )
}
