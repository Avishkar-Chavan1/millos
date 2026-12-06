# MillOS interface design system

## Identity

Industrial clarity and strong hierarchy. Use charcoal `#17212B`, slate `#344454`, off-white `#F7F8F8`, white, green `#16845B`, steel blue `#52738A`, border `#E2E7E9`, amber `#B7791F`, and red `#C04444`. Use status colors only for meaning. No purple gradients, emoji navigation, excessive glass effects or unnecessary motion.

## Type and layout

Use a neutral, legible sans-serif (Inter/Geist or system fallback), tabular numerals for measured values, clear labels and tight but comfortable vertical rhythm. Desktop shell: compact dark/white sidebar, low-height top bar, content title/actions, sections, tables and restrained status chips. Mobile: single-column flow, thumb-sized actions, persistent route access, no horizontal overflow.

## Components and states

Buttons, form fields, selects, tables, tabs, status tags, inline alerts, dialogs, tooltips, loading skeletons, error/retry panels, empty states and toast messages must share spacing, focus treatment and semantics. Every data view shows source and freshness when applicable. No fictional live readings; synthetic demonstration data must carry a visible label.

## Accessibility baseline

Keyboard navigation, visible focus, semantic landmarks/labels, contrast, accessible validation messages, status communicated with text and color, reduced motion, and responsive zoom. English first; use translation keys and avoid text baked into imagery to enable Marathi/Hindi later.

This is the design specification. Component implementation and an accessibility audit remain in progress.
