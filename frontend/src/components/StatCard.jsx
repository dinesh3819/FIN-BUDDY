import { Card, Group, Text, ThemeIcon } from '@mantine/core'

export default function StatCard({ label, value, icon: Icon, color = 'brand', hint }) {
  return (
    <Card padding="md">
      <Group justify="space-between" align="flex-start" wrap="nowrap">
        <div style={{ minWidth: 0 }}>
          <Text size="xs" c="dimmed" fw={500} tt="uppercase" style={{ letterSpacing: '0.04em' }}>{label}</Text>
          <Text component="div" fz={26} fw={700} mt={4} className="tabular" lh={1.15}>{value}</Text>
          {hint && <Text size="xs" c="dimmed" mt={4}>{hint}</Text>}
        </div>
        {Icon && <ThemeIcon variant="light" color={color} size={40} radius="md" visibleFrom="xs" style={{ flexShrink: 0 }}><Icon size={22} stroke={1.6} /></ThemeIcon>}
      </Group>
    </Card>
  )
}
