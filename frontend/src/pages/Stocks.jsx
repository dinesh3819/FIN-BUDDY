import { Alert, Badge, Button, Card, Group, NumberInput, SimpleGrid, Table, Text, Title } from '@mantine/core'
import { IconAlertTriangle, IconArrowDownRight, IconArrowUpRight, IconBulb, IconInfoCircle, IconLock, IconTrendingUp } from '@tabler/icons-react'
import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import PageHeader from '../components/PageHeader'
import StatCard from '../components/StatCard'
import { LoadingState } from '../components/States'
import { TIER_COLOR, tierLabel, num, titleCase } from '../lib/format'
import { notifyError, notifySuccess } from '../lib/notify'
import { useStore } from '../store'

const MAX_QTY = 10_000

function Change({ value }) {
  const up = value >= 0
  const Icon = up ? IconArrowUpRight : IconArrowDownRight
  return (
    <Group gap={2} wrap="nowrap" c={up ? 'teal.7' : 'red.7'}>
      <Icon size={14} /><Text size="sm" fw={600} className="tabular">{Math.abs(value).toFixed(1)}%</Text>
    </Group>
  )
}

export default function Stocks() {
  const { tr, user } = useStore()
  const [market, setMarket] = useState(null)
  const [portfolio, setPortfolio] = useState(null)
  const [qty, setQty] = useState({})
  // Mirrors the server gate (advanced+). The server still enforces it; this just avoids
  // calling (and polling) an API the user cannot use yet.
  const [locked, setLocked] = useState(!['advanced', 'expert'].includes(user.literacy_tier))
  const [pending, setPending] = useState(null)

  const load = useCallback(async () => {
    try {
      const [m, p] = await Promise.all([api('/api/sim/stocks/market'), api('/api/sim/stocks/portfolio')])
      setMarket(m); setPortfolio(p)
    } catch (e) { if (e.status === 403) setLocked(true) }
  }, [])
  useEffect(() => {
    if (locked) return undefined
    load()
    const id = setInterval(() => { if (document.visibilityState === 'visible') load() }, 5000)
    return () => clearInterval(id)
  }, [load, locked])

  const quantityOf = (s) => qty[s] ?? 1
  const qtyError = (s) => {
    const q = quantityOf(s)
    return Number.isInteger(q) && q >= 1 && q <= MAX_QTY ? null : `1 to ${num(MAX_QTY)}`
  }

  const order = async (symbol, side) => {
    if (qtyError(symbol)) return
    setPending(`${symbol}:${side}`)
    try {
      const r = await api('/api/sim/stocks/order', { method: 'POST', body: { symbol, side, quantity: quantityOf(symbol) } })
      notifySuccess(`${side === 'buy' ? 'Bought' : 'Sold'} ${r.quantity} ${r.symbol} at ${r.price} coins` +
        (r.behavior_flag === 'panic_sell' ? '. Selling during a crash locks in losses.' : ''))
      load()
    } catch (e) { notifyError(e, 'Order not placed') } finally { setPending(null) }
  }

  if (locked) {
    return (
      <>
        <PageHeader title={tr('stocks')} />
        <Card maw={620}>
          <Group gap="md" mb="sm"><IconLock size={22} color="var(--mantine-color-dimmed)" /><Title order={3}>Unlocks at the Advanced level</Title></Group>
          <Text size="sm" c="dimmed" mb="md">{tr('locked_stocks')}</Text>
          <Group gap="xs" mb="lg"><Text size="sm">Your current level</Text><Badge color={TIER_COLOR[user.literacy_tier]}>{tierLabel(user.literacy_tier)}</Badge></Group>
          <Button component={Link} to="/learn">Continue learning</Button>
        </Card>
      </>
    )
  }
  if (!market) return <LoadingState label="Opening the market" />

  return (
    <>
      <PageHeader title={tr('stocks')} description="A practice market with simulated prices and FinBuddy coins. Not real money, not investment advice." />
      {market.phase === 'crash' && <Alert color="red" variant="light" icon={<IconAlertTriangle size={18} />} mb="lg" title="Market crash">{tr('crash_warning')}</Alert>}
      {market.phase === 'recovery' && <Alert color="teal" variant="light" icon={<IconTrendingUp size={18} />} mb="lg">{tr('recovery_note')}</Alert>}

      {portfolio && (
        <SimpleGrid cols={{ base: 1, xs: 3 }} spacing="md" mb="lg">
          <StatCard label="Cash" value={num(portfolio.cash_coins)} hint="coins available" />
          <StatCard label="Holdings value" value={num(portfolio.holdings_value)} hint="at current prices" />
          <StatCard label="Total" value={num(portfolio.cash_coins + portfolio.holdings_value)} hint={`market tick ${market.tick}`} />
        </SimpleGrid>
      )}

      <Card mb="lg" padding={0}>
        <Group justify="space-between" p="lg" pb="sm"><Title order={3}>{tr('market')}</Title><Badge variant="dot" color={market.phase === 'crash' ? 'red' : 'teal'}>{titleCase(market.phase || 'normal')}</Badge></Group>
        <Table.ScrollContainer minWidth={640}>
          <Table verticalSpacing="sm" highlightOnHover>
            <Table.Thead><Table.Tr><Table.Th pl="lg">Stock</Table.Th><Table.Th ta="right">Price</Table.Th><Table.Th>Change</Table.Th><Table.Th w={130}>Quantity</Table.Th><Table.Th ta="right">Cost</Table.Th><Table.Th pr="lg" /></Table.Tr></Table.Thead>
            <Table.Tbody>
              {market.stocks.map((s) => {
                const chg = ((s.price - s.base) / s.base) * 100
                const err = qtyError(s.symbol)
                const cost = err ? null : Math.round(s.price * quantityOf(s.symbol))
                return (
                  <Table.Tr key={s.symbol}>
                    <Table.Td pl="lg"><Text fw={600} size="sm">{s.symbol}</Text><Text size="xs" c="dimmed">{s.name}</Text></Table.Td>
                    <Table.Td ta="right"><Text size="sm" className="tabular">{num(s.price)}</Text></Table.Td>
                    <Table.Td><Change value={chg} /></Table.Td>
                    <Table.Td>
                      <NumberInput size="xs" min={1} max={MAX_QTY} allowDecimal={false} allowNegative={false} value={quantityOf(s.symbol)}
                        error={err} aria-label={`Quantity of ${s.symbol}`} onChange={(v) => setQty({ ...qty, [s.symbol]: v === '' ? '' : Number(v) })} />
                    </Table.Td>
                    <Table.Td ta="right"><Text size="sm" className="tabular" c="dimmed">{cost === null ? '-' : num(cost)}</Text></Table.Td>
                    <Table.Td pr="lg">
                      <Group gap={6} justify="flex-end" wrap="nowrap">
                        <Button size="xs" disabled={!!err || (portfolio && cost > portfolio.cash_coins)} loading={pending === `${s.symbol}:buy`} onClick={() => order(s.symbol, 'buy')}>{tr('buy')}</Button>
                        <Button size="xs" variant="light" color="red" disabled={!!err} loading={pending === `${s.symbol}:sell`} onClick={() => order(s.symbol, 'sell')}>{tr('sell')}</Button>
                      </Group>
                    </Table.Td>
                  </Table.Tr>
                )
              })}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      </Card>

      {portfolio && (
        <Card padding={0}>
          <Title order={3} p="lg" pb="sm">{tr('portfolio')}</Title>
          {portfolio.holdings.length === 0 ? <Text size="sm" c="dimmed" px="lg" pb="lg">You don&apos;t own any shares yet.</Text> : (
            <Table.ScrollContainer minWidth={520}>
              <Table verticalSpacing="sm">
                <Table.Thead><Table.Tr><Table.Th pl="lg">Stock</Table.Th><Table.Th ta="right">Quantity</Table.Th><Table.Th ta="right">Average price</Table.Th><Table.Th ta="right">Current</Table.Th><Table.Th pr="lg">Return</Table.Th></Table.Tr></Table.Thead>
                <Table.Tbody>
                  {portfolio.holdings.map((h) => (
                    <Table.Tr key={h.symbol}>
                      <Table.Td pl="lg" fw={600}>{h.symbol}</Table.Td><Table.Td ta="right">{h.quantity}</Table.Td>
                      <Table.Td ta="right">{num(h.avg_price)}</Table.Td><Table.Td ta="right">{num(h.current_price)}</Table.Td>
                      <Table.Td pr="lg"><Change value={h.pnl_pct} /></Table.Td>
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            </Table.ScrollContainer>
          )}
          <Alert color="blue" variant="light" icon={<IconBulb size={18} />} m="lg" mt="sm">{portfolio.behavior_insight}</Alert>
        </Card>
      )}
      <Group gap={6} mt="md" c="dimmed"><IconInfoCircle size={14} /><Text size="xs">Prices refresh every 5 seconds while this page is open.</Text></Group>
    </>
  )
}
