import { Badge, Button, Card, Group, MultiSelect, PasswordInput, SimpleGrid, Table, Text, TextInput, Title } from '@mantine/core'
import { useForm } from '@mantine/form'
import { IconCircleCheck, IconInbox, IconMessageCircle, IconSearch, IconUserPlus, IconUsers, IconUserShield } from '@tabler/icons-react'
import { useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import PageHeader from '../components/PageHeader'
import StatCard from '../components/StatCard'
import { TIER_COLOR, tierLabel, num } from '../lib/format'
import { notifyError, notifySuccess } from '../lib/notify'
import { rules } from '../lib/validation'
import { LANGUAGES } from '../i18n'

const EMPTY = { name: '', email: '', username: '', password: '', ngo_name: '', certification_id: '', languages: ['en', 'hi'] }

function ProvisionForm({ onDone }) {
  const [busy, setBusy] = useState(false)
  const form = useForm({
    validateInputOnBlur: true,
    initialValues: EMPTY,
    validate: {
      name: rules.name, email: rules.email, username: rules.username, password: rules.password,
      ngo_name: (v) => (v.trim().length < 3 ? 'Enter the organisation name' : v.length > 120 ? 'At most 120 characters' : null),
      certification_id: rules.certification,
      languages: (v) => (v.length ? null : 'Choose at least one language'),
    },
  })
  const submit = form.onSubmit(async (v) => {
    setBusy(true)
    try {
      const r = await api('/api/admin/ngo', { method: 'POST', body: { ...v, name: v.name.trim(), email: v.email.trim(),
        username: v.username.trim(), ngo_name: v.ngo_name.trim(), certification_id: v.certification_id.trim().toUpperCase() } })
      notifySuccess(`Mentor @${r.username} created for ${r.ngo_name}`)
      form.reset(); onDone()
    } catch (e) {
      if (e.fields) form.setErrors(e.fields)
      notifyError(e, 'Mentor not created')
    } finally { setBusy(false) }
  })
  return (
    <Card mb="lg">
      <Title order={3}>Provision a certified NGO mentor</Title>
      <Text size="sm" c="dimmed" mb="md">Mentor accounts are created here only, after offline certification. There is no public mentor signup.</Text>
      <form onSubmit={submit} noValidate>
        <SimpleGrid cols={{ base: 1, sm: 2 }} spacing="sm">
          <TextInput label="Full name" withAsterisk maxLength={80} {...form.getInputProps('name')} />
          <TextInput label="Email" type="email" withAsterisk maxLength={254} {...form.getInputProps('email')} />
          <TextInput label="Username" withAsterisk maxLength={32} {...form.getInputProps('username')} />
          <PasswordInput label="Temporary password" withAsterisk maxLength={128} description="At least 8 characters with a letter and a number"
            {...form.getInputProps('password')} />
          <TextInput label="NGO name" withAsterisk maxLength={120} {...form.getInputProps('ngo_name')} />
          <TextInput label="Certification ID" withAsterisk maxLength={40} placeholder="NGO-IND-2026-0001"
            {...form.getInputProps('certification_id')} />
        </SimpleGrid>
        <MultiSelect mt="sm" label="Languages the mentor speaks" withAsterisk data={LANGUAGES.map((l) => ({ value: l.code, label: l.label }))}
          {...form.getInputProps('languages')} />
        <Button type="submit" mt="md" loading={busy} leftSection={<IconUserPlus size={16} />}>Create mentor</Button>
      </form>
    </Card>
  )
}

export default function Admin() {
  const [stats, setStats] = useState(null)
  const [ngos, setNgos] = useState([])
  const [users, setUsers] = useState([])
  const [query, setQuery] = useState('')

  const load = () => {
    api('/api/admin/stats').then(setStats).catch(notifyError)
    api('/api/admin/ngo').then((r) => setNgos(r.ngos)).catch(() => {})
    api('/api/admin/users').then((r) => setUsers(r.users)).catch(() => {})
  }
  useEffect(load, [])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    return q ? users.filter((u) => `${u.name} ${u.username}`.toLowerCase().includes(q)) : users
  }, [users, query])

  return (
    <>
      <PageHeader title="Admin console" description="Platform health, mentor provisioning and learners." />
      <SimpleGrid cols={{ base: 2, sm: 3, lg: 5 }} spacing="md" mb="lg">
        <StatCard label="Learners" value={num(stats?.total_users)} icon={IconUsers} />
        <StatCard label="Mentors" value={num(stats?.total_mentors)} icon={IconUserShield} color="violet" />
        <StatCard label="Open cases" value={num(stats?.open_cases)} icon={IconInbox} color="orange" />
        <StatCard label="Active cases" value={num(stats?.active_cases)} icon={IconMessageCircle} color="blue" />
        <StatCard label="Resolved" value={num(stats?.resolved_cases)} icon={IconCircleCheck} color="teal" />
      </SimpleGrid>

      <ProvisionForm onDone={load} />

      <Card mb="lg" padding={0}>
        <Title order={3} p="lg" pb="sm">Certified NGOs</Title>
        <Table.ScrollContainer minWidth={620}>
          <Table verticalSpacing="sm" highlightOnHover>
            <Table.Thead><Table.Tr><Table.Th pl="lg">Mentor</Table.Th><Table.Th>NGO</Table.Th><Table.Th>Certification</Table.Th><Table.Th>Languages</Table.Th><Table.Th ta="right" pr="lg">Active cases</Table.Th></Table.Tr></Table.Thead>
            <Table.Tbody>
              {ngos.map((n) => (
                <Table.Tr key={n.mentor_id}>
                  <Table.Td pl="lg" fw={500}>{n.name}</Table.Td><Table.Td>{n.ngo_name}</Table.Td>
                  <Table.Td><Text size="sm" ff="monospace">{n.certification_id}</Text></Table.Td>
                  <Table.Td><Group gap={4}>{n.languages.map((l) => <Badge key={l} size="sm" variant="outline" color="gray">{l.toUpperCase()}</Badge>)}</Group></Table.Td>
                  <Table.Td ta="right" pr="lg" className="tabular">{n.active_cases}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      </Card>

      <Card padding={0}>
        <Group justify="space-between" p="lg" pb="sm" wrap="wrap">
          <Title order={3}>Learners</Title>
          <TextInput placeholder="Search name or username" leftSection={<IconSearch size={16} />} value={query} maxLength={80}
            onChange={(e) => setQuery(e.target.value)} w={260} aria-label="Search learners" />
        </Group>
        <Table.ScrollContainer minWidth={520}>
          <Table verticalSpacing="sm" highlightOnHover>
            <Table.Thead><Table.Tr><Table.Th pl="lg">Name</Table.Th><Table.Th>Username</Table.Th><Table.Th>Level</Table.Th><Table.Th pr="lg">Language</Table.Th></Table.Tr></Table.Thead>
            <Table.Tbody>
              {filtered.map((u) => (
                <Table.Tr key={u.id}>
                  <Table.Td pl="lg" fw={500}>{u.name}</Table.Td><Table.Td c="dimmed">@{u.username}</Table.Td>
                  <Table.Td><Badge color={TIER_COLOR[u.tier]}>{tierLabel(u.tier)}</Badge></Table.Td>
                  <Table.Td pr="lg">{u.language.toUpperCase()}</Table.Td>
                </Table.Tr>
              ))}
              {filtered.length === 0 && <Table.Tr><Table.Td colSpan={4} ta="center" c="dimmed" py="lg">No learners match your search.</Table.Td></Table.Tr>}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      </Card>
    </>
  )
}
