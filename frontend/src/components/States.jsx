import { Alert, Button, Center, Loader, Stack, Text, ThemeIcon } from '@mantine/core'
import { IconAlertCircle, IconInbox } from '@tabler/icons-react'

export function LoadingState({ label = 'Loading' }) {
  return (
    <Center py={60}>
      <Stack align="center" gap="sm"><Loader size="md" /><Text c="dimmed" size="sm">{label}</Text></Stack>
    </Center>
  )
}

export function ErrorState({ message, onRetry, children }) {
  return (
    <Alert variant="light" color="red" icon={<IconAlertCircle size={18} />} title="Something needs your attention">
      <Text size="sm">{message}</Text>
      {children}
      {onRetry && <Button size="xs" variant="light" color="red" mt="sm" onClick={onRetry}>Try again</Button>}
    </Alert>
  )
}

export function EmptyState({ title, description, icon: Icon = IconInbox, action }) {
  return (
    <Center py={40}>
      <Stack align="center" gap={6} maw={380} ta="center">
        <ThemeIcon variant="light" color="gray" size={48} radius="xl"><Icon size={24} stroke={1.5} /></ThemeIcon>
        <Text fw={600}>{title}</Text>
        {description && <Text size="sm" c="dimmed">{description}</Text>}
        {action}
      </Stack>
    </Center>
  )
}
