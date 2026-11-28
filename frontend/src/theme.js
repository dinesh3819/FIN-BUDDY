import { createTheme } from '@mantine/core'

// Brand: a calm emerald that reads as "money you can trust". Shades 0-9, light to dark.
const brand = ['#e8f7f0', '#d3ede1', '#a6dac2', '#76c6a1', '#4fb485', '#36a873', '#27a069',
  '#178a58', '#0b7a4d', '#00693f']

export const theme = createTheme({
  primaryColor: 'brand',
  primaryShade: { light: 7, dark: 5 },
  colors: { brand },
  fontFamily: 'Inter Variable, Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif',
  fontFamilyMonospace: 'ui-monospace, SFMono-Regular, Menlo, monospace',
  headings: {
    fontFamily: 'Inter Variable, Inter, system-ui, sans-serif',
    fontWeight: '650',
    sizes: { h1: { fontSize: '1.75rem', lineHeight: '1.25' }, h2: { fontSize: '1.375rem' }, h3: { fontSize: '1.125rem' } },
  },
  defaultRadius: 'md',
  cursorType: 'pointer',
  components: {
    Card: { defaultProps: { withBorder: true, radius: 'lg', padding: 'lg', shadow: 'none' } },
    Paper: { defaultProps: { radius: 'lg' } },
    Button: { defaultProps: { radius: 'md' } },
    TextInput: { defaultProps: { radius: 'md' } },
    PasswordInput: { defaultProps: { radius: 'md' } },
    NumberInput: { defaultProps: { radius: 'md', thousandSeparator: ',' } },
    Select: { defaultProps: { radius: 'md', allowDeselect: false, checkIconPosition: 'right' } },
    Badge: { defaultProps: { radius: 'sm', variant: 'light' }, styles: { root: { textTransform: 'none', fontWeight: 600, letterSpacing: 0 } } },
    Tooltip: { defaultProps: { withArrow: true, openDelay: 300 } },
  },
})
