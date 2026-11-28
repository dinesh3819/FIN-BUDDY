// Brand mark: a rising bar chart inside a rounded shield, drawn as inline SVG.
export default function Logo({ size = 32, withText = true }) {
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 10 }}>
      <svg width={size} height={size} viewBox="0 0 40 40" aria-hidden="true">
        <rect x="2" y="2" width="36" height="36" rx="10" fill="var(--mantine-color-brand-7)" />
        <rect x="10" y="22" width="5" height="9" rx="1.5" fill="#fff" opacity="0.7" />
        <rect x="17.5" y="16" width="5" height="15" rx="1.5" fill="#fff" opacity="0.85" />
        <rect x="25" y="10" width="5" height="21" rx="1.5" fill="#fff" />
      </svg>
      {withText && (
        <span style={{ fontWeight: 700, fontSize: size * 0.58, letterSpacing: '-0.02em', color: 'var(--mantine-color-text)' }}>
          FinBuddy
        </span>
      )}
    </span>
  )
}
