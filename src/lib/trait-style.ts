import type { TraitStyle } from '@/data/types'

const LABELS: Record<TraitStyle, string> = {
  bronze: 'Bronze',
  silver: 'Silver',
  gold: 'Gold',
  prismatic: 'Prismatic',
  unique: 'Unique',
}

/** The tier's name as the game calls it, or null when the style isn't known */
export function traitStyleLabel(style: TraitStyle | null | undefined): string | null {
  return style ? LABELS[style] : null
}

/**
 * The tiers a trait filter can ask for, named by style: one option for each run of tiers
 * that share a style, starting at the run's first tier ("Silver+" is that tier or better).
 * A trait whose styles aren't known can only be asked for active.
 */
export function tierOptions(styles: TraitStyle[]): { value: string; label: string }[] {
  const options: { value: string; label: string }[] = []
  styles.forEach((style, index) => {
    if (index > 0 && styles[index - 1] === style) return
    const label = LABELS[style]
    options.push({ value: String(index + 1), label: style === 'unique' || styles.length === 1 ? label : `${label}+` })
  })
  return options.length > 0 ? options : [{ value: '1', label: 'Active' }]
}

/** The option a minimum tier falls in: the last one that starts at or below it */
export function selectedTier(options: { value: string }[], minTier: number): string {
  let chosen = options[0].value
  for (const option of options) if (Number(option.value) <= minTier) chosen = option.value
  return chosen
}
