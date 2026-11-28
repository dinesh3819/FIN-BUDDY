import { AppShell, Avatar, Burger, Group, Menu, NavLink as MNavLink, ScrollArea, Select, Stack, Text, UnstyledButton } from '@mantine/core'
import { useDisclosure } from '@mantine/hooks'
import {
  IconBuildingBank, IconChartLine, IconChevronDown, IconFlask, IconInbox, IconLayoutDashboard, IconLogout,
  IconMessageCircle, IconSchool, IconSettings, IconShieldCheck, IconTargetArrow, IconUsersGroup,
} from '@tabler/icons-react'
import { Suspense, lazy, useEffect } from 'react'
import { Link, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import Logo from './components/Logo'
import { LoadingState } from './components/States'
import { LANGUAGES } from './i18n'
import Auth from './pages/Auth'
import { useStore } from './store'

// Route-level code splitting: each page downloads only when first visited.
const Admin = lazy(() => import('./pages/Admin'))
const Assessment = lazy(() => import('./pages/Assessment'))
const BankSim = lazy(() => import('./pages/BankSim'))
const Chat = lazy(() => import('./pages/Chat'))
const Dashboard = lazy(() => import('./pages/Dashboard'))
const FailureLab = lazy(() => import('./pages/FailureLab'))
const Fraud = lazy(() => import('./pages/Fraud'))
const Learn = lazy(() => import('./pages/Learn'))
const NgoPortal = lazy(() => import('./pages/NgoPortal'))
const Planner = lazy(() => import('./pages/Planner'))
const Settings = lazy(() => import('./pages/Settings'))
const Stocks = lazy(() => import('./pages/Stocks'))

function navFor(role) {
  if (role === 'NGO_MENTOR') return [{ group: 'Mentoring', items: [['/ngo', 'case_queue', IconInbox]] }]
  if (role === 'SUPER_ADMIN') {
    return [{ group: 'Administration', items: [['/admin', 'admin_console', IconUsersGroup], ['/lab', 'failure_lab', IconFlask]] }]
  }
  return [
    { group: null, items: [['/', 'dashboard', IconLayoutDashboard]] },
    { group: 'nav_learn', items: [['/learn', 'learn', IconSchool], ['/planner', 'planner', IconTargetArrow]] },
    { group: 'nav_practice', items: [['/bank', 'bank_sim', IconBuildingBank], ['/fraud', 'fraud_shield', IconShieldCheck],
      ['/stocks', 'stocks', IconChartLine]] },
    { group: 'nav_assistant', items: [['/chat', 'chat', IconMessageCircle], ['/lab', 'failure_lab', IconFlask]] },
  ]
}

function Navigation({ onNavigate }) {
  const { user, tr } = useStore()
  const { pathname } = useLocation()
  return (
    <Stack gap="lg">
      {navFor(user.role).map(({ group, items }) => (
        <Stack gap={2} key={group || 'root'}>
          {group && <Text size="xs" fw={600} c="dimmed" tt="uppercase" px="sm" mb={4} style={{ letterSpacing: '0.06em' }}>{tr(group)}</Text>}
          {items.map(([to, key, Icon]) => (
            <MNavLink key={to} component={Link} to={to} label={tr(key)} onClick={onNavigate}
              active={to === '/' ? pathname === '/' : pathname.startsWith(to)}
              leftSection={<Icon size={18} stroke={1.6} />} variant="light" style={{ borderRadius: 8 }} />
          ))}
        </Stack>
      ))}
    </Stack>
  )
}

function UserMenu() {
  const { user, logout, tr } = useStore()
  const nav = useNavigate()
  const initials = user.name.split(/\s+/).map((p) => p[0]).slice(0, 2).join('').toUpperCase()
  return (
    <Menu position="bottom-end" width={220} shadow="md">
      <Menu.Target>
        <UnstyledButton aria-label="Account menu">
          <Group gap={8} wrap="nowrap">
            <Avatar color="brand" radius="xl" size={34}>{initials}</Avatar>
            <div className="hide-xs" style={{ lineHeight: 1.2 }}>
              <Text size="sm" fw={600} truncate maw={140}>{user.name}</Text>
              <Text size="xs" c="dimmed">@{user.username}</Text>
            </div>
            <IconChevronDown size={14} className="hide-xs" />
          </Group>
        </UnstyledButton>
      </Menu.Target>
      <Menu.Dropdown>
        {user.role === 'USER' && (
          <Menu.Item leftSection={<IconSettings size={16} />} onClick={() => nav('/settings')}>{tr('settings')}</Menu.Item>
        )}
        <Menu.Item color="red" leftSection={<IconLogout size={16} />} onClick={logout}>{tr('logout')}</Menu.Item>
      </Menu.Dropdown>
    </Menu>
  )
}

export default function App() {
  const { user, loading, tr, lang, setLanguage } = useStore()
  const [opened, { toggle, close }] = useDisclosure()
  const { pathname } = useLocation()
  useEffect(() => { close(); window.scrollTo(0, 0) }, [pathname, close])

  if (loading) return <LoadingState label="Starting FinBuddy" />
  if (!user) return <Auth />

  const home = user.role === 'NGO_MENTOR' ? '/ngo' : user.role === 'SUPER_ADMIN' ? '/admin' : '/'
  return (
    <AppShell header={{ height: 64 }} navbar={{ width: 256, breakpoint: 'sm', collapsed: { mobile: !opened } }} padding="lg">
      <AppShell.Header px="md">
        <Group h="100%" justify="space-between" wrap="nowrap">
          <Group gap="sm" wrap="nowrap">
            <Burger opened={opened} onClick={toggle} hiddenFrom="sm" size="sm" aria-label={opened ? tr('close_menu') : tr('open_menu')} />
            <Link to={home} style={{ textDecoration: 'none' }} aria-label="FinBuddy home"><Logo size={30} /></Link>
          </Group>
          <Group gap="md" wrap="nowrap">
            <Select aria-label={tr('change_language')} size="xs" w={118} value={lang} onChange={(v) => v && setLanguage(v)}
              data={LANGUAGES.map((l) => ({ value: l.code, label: l.label }))} comboboxProps={{ withinPortal: true }} />
            <UserMenu />
          </Group>
        </Group>
      </AppShell.Header>
      <AppShell.Navbar p="md">
        <AppShell.Section grow component={ScrollArea}><Navigation onNavigate={close} /></AppShell.Section>
        <AppShell.Section>
          <Text size="xs" c="dimmed" px="sm">{tr('footer_note')}</Text>
        </AppShell.Section>
      </AppShell.Navbar>
      <AppShell.Main className="app-main">
        <Suspense fallback={<LoadingState />}>
          <div className="page">
            <Routes>
              {user.role === 'USER' && (
                <>
                  <Route path="/" element={<Dashboard />} />
                  <Route path="/assessment" element={<Assessment />} />
                  <Route path="/learn" element={<Learn />} />
                  <Route path="/planner" element={<Planner />} />
                  <Route path="/bank" element={<BankSim />} />
                  <Route path="/fraud" element={<Fraud />} />
                  <Route path="/stocks" element={<Stocks />} />
                  <Route path="/chat" element={<Chat />} />
                  <Route path="/lab" element={<FailureLab />} />
                  <Route path="/settings" element={<Settings />} />
                </>
              )}
              {user.role === 'NGO_MENTOR' && <Route path="/ngo" element={<NgoPortal />} />}
              {user.role === 'SUPER_ADMIN' && <Route path="/admin" element={<Admin />} />}
              {user.role === 'SUPER_ADMIN' && <Route path="/lab" element={<FailureLab />} />}
              <Route path="*" element={<Navigate to={home} replace />} />
            </Routes>
          </div>
        </Suspense>
      </AppShell.Main>
    </AppShell>
  )
}
