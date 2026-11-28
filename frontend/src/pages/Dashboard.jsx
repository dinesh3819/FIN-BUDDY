import { Badge, Button, Card, Grid, Group, Progress, SimpleGrid, Stack, Table, Text, ThemeIcon, Title } from '@mantine/core'
import {
  IconArrowRight, IconBuildingBank, IconCoin, IconMessageCircle, IconRosetteDiscountCheck, IconShieldCheck,
  IconSparkles, IconStar, IconTrophy,
} from '@tabler/icons-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import PageHeader from '../components/PageHeader'
import StatCard from '../components/StatCard'
import { EmptyState } from '../components/States'
import { TIER_COLOR, tierLabel, num, titleCase } from '../lib/format'
import { useStore } from '../store'

const QUICK = [
  ['/chat', IconMessageCircle, 'Ask FinBuddy', 'Questions about cards, loans or savings'],
  ['/fraud', IconShieldCheck, 'Check a message', 'Is that SMS or link safe?'],
  ['/bank', IconBuildingBank, 'Practise at the bank', 'Open an account, deposit, apply for a loan'],
]

const UPDATE_COLOR = { alert: 'red', scheme: 'brand', economy: 'blue' }

function greeting() {
  const h = new Date().getHours()
  return h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening'
}

export default function Dashboard() {
  const { user, tr } = useStore()
  const [wallet, setWallet] = useState(null)
  const [updates, setUpdates] = useState(null)
  const [txns, setTxns] = useState([])
  const [plan, setPlan] = useState(null)

  useEffect(() => {
    api('/api/wallet').then(setWallet).catch(() => setWallet({}))
    api('/api/planner/updates').then((r) => setUpdates(r.updates)).catch(() => setUpdates([]))
    api('/api/wallet/transactions').then((r) => setTxns(r.transactions.slice(0, 6))).catch(() => {})
    if (user.literacy_tier !== 'unassessed') api('/api/learning/plan').then(setPlan).catch(() => {})
  }, [user.literacy_tier])

  const nextLesson = plan?.modules.flatMap((m) => m.lessons).find((l) => !l.completed)
  const firstName = user.name.split(' ')[0]

  return (
    <>
      <PageHeader eyebrow={new Date().toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long' })}
        title={`${greeting()}, ${firstName}`} description="Here is where you stand and what to do next." />

      {user.literacy_tier === 'unassessed' && (
        <Card mb="lg" style={{ background: 'var(--mantine-color-brand-0)', borderColor: 'var(--mantine-color-brand-2)' }}>
          <Group justify="space-between" wrap="wrap" gap="md">
            <Group wrap="nowrap" gap="md" align="flex-start">
              <ThemeIcon size={44} radius="md"><IconSparkles size={24} /></ThemeIcon>
              <div>
                <Text fw={650} size="lg">{tr('take_assessment')}</Text>
                <Text size="sm" c="dimmed" maw={560}>{tr('assessment_intro')}</Text>
              </div>
            </Group>
            <Button component={Link} to="/assessment" rightSection={<IconArrowRight size={16} />}>{tr('start')}</Button>
          </Group>
        </Card>
      )}

      <SimpleGrid cols={{ base: 2, md: 4 }} spacing="md" mb="lg">
        <StatCard label={tr('coins')} value={num(wallet?.coins)} icon={IconCoin} color="yellow" hint="Practice currency" />
        <StatCard label={tr('xp')} value={num(wallet?.xp)} icon={IconStar} color="orange" />
        <StatCard label={tr('level')} value={wallet?.level ?? '-'} icon={IconTrophy} color="grape" />
        <StatCard label={tr('tier')} value={<Badge size="lg" color={TIER_COLOR[user.literacy_tier]}>{tierLabel(user.literacy_tier)}</Badge>}
          icon={IconRosetteDiscountCheck} />
      </SimpleGrid>

      <Grid gutter="lg">
        <Grid.Col span={{ base: 12, md: 7 }}>
          <Stack gap="lg">
            {plan && (
              <Card>
                <Group justify="space-between" mb="xs">
                  <Title order={3}>{tr('my_plan')}</Title>
                  <Text size="sm" fw={600} className="tabular">{plan.progress_pct}%</Text>
                </Group>
                <Progress value={plan.progress_pct} size="md" radius="xl" mb="md" aria-label="Learning progress" />
                {nextLesson ? (
                  <Group justify="space-between" wrap="wrap" gap="sm">
                    <div><Text size="xs" c="dimmed">Up next</Text><Text fw={600}>{nextLesson.title}</Text></div>
                    <Button component={Link} to="/learn" variant="light" rightSection={<IconArrowRight size={16} />}>Continue</Button>
                  </Group>
                ) : <Text size="sm" c="dimmed">You have finished every lesson in your plan. Well done.</Text>}
              </Card>
            )}
            <Card>
              <Title order={3} mb="sm">{tr('updates')}</Title>
              {updates === null ? null : updates.length === 0 ? (
                <EmptyState title="Nothing new" description="Updates that match your profile will appear here." />
              ) : (
                <Stack gap={0}>
                  {updates.map((u, i) => (
                    <div key={i} style={{ padding: '12px 0', borderTop: i ? '1px solid var(--fb-border)' : 'none' }}>
                      <Badge size="sm" color={UPDATE_COLOR[u.tag] || 'gray'} mb={6}>{titleCase(u.tag)}</Badge>
                      <Text fw={600} size="sm">{u.title}</Text>
                      <Text size="sm" c="dimmed">{u.body}</Text>
                    </div>
                  ))}
                </Stack>
              )}
            </Card>
          </Stack>
        </Grid.Col>
        <Grid.Col span={{ base: 12, md: 5 }}>
          <Stack gap="lg">
            <Card>
              <Title order={3} mb="sm">Quick actions</Title>
              <Stack gap="xs">
                {QUICK.map(([to, Icon, title, text]) => (
                  <Button key={to} component={Link} to={to} variant="default" h="auto" py="sm" justify="space-between"
                    rightSection={<IconArrowRight size={16} />}
                    styles={{ inner: { justifyContent: 'space-between' }, label: { flex: 1, whiteSpace: 'normal' } }}>
                    <Group gap="sm" wrap="nowrap">
                      <ThemeIcon variant="light" size={34}><Icon size={18} /></ThemeIcon>
                      <div style={{ textAlign: 'left' }}>
                        <Text size="sm" fw={600}>{title}</Text>
                        <Text size="xs" c="dimmed" fw={400}>{text}</Text>
                      </div>
                    </Group>
                  </Button>
                ))}
              </Stack>
            </Card>
            <Card>
              <Title order={3} mb="sm">Recent activity</Title>
              {txns.length === 0 ? <Text size="sm" c="dimmed">Complete lessons and practice to earn coins.</Text> : (
                <Table verticalSpacing="xs">
                  <Table.Tbody>
                    {txns.map((t, i) => (
                      <Table.Tr key={i}>
                        <Table.Td><Text size="sm">{t.reason}</Text></Table.Td>
                        <Table.Td ta="right">
                          <Text size="sm" fw={600} c={t.coins >= 0 ? 'teal.7' : 'red.7'} className="tabular">
                            {t.coins >= 0 ? '+' : ''}{t.coins}
                          </Text>
                        </Table.Td>
                      </Table.Tr>
                    ))}
                  </Table.Tbody>
                </Table>
              )}
            </Card>
          </Stack>
        </Grid.Col>
      </Grid>
    </>
  )
}
