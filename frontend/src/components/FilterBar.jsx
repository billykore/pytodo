import { Button } from '@/components/ui/button';
import { itemsLeft } from '../format.js';

export const FILTERS = [
  ['all', 'All'],
  ['active', 'Active'],
  ['completed', 'Completed'],
];

/**
 * Remaining count and the All / Active / Completed view switch.
 *
 * Uses three `Button`s with `aria-pressed` rather than `ToggleGroup`: the toggle marks its
 * pressed item with the grey muted fill, while the spec keeps the selected filter in the
 * primary color (FR-004) and constitution V forbids restyling it here (research.md §8).
 * @param {{remaining: number, filter: string, onFilter: (filter: string) => void}} props
 */
export default function FilterBar({ remaining, filter, onFilter }) {
  return (
    <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
      <span className="text-sm text-muted-foreground" aria-live="polite">
        {itemsLeft(remaining)}
      </span>
      <div className="flex gap-1" role="group" aria-label="Filter todos">
        {FILTERS.map(([value, label]) => (
          <Button
            key={value}
            variant={filter === value ? 'default' : 'ghost'}
            className="h-10 px-3"
            aria-pressed={filter === value}
            onClick={() => onFilter(value)}
          >
            {label}
          </Button>
        ))}
      </div>
    </div>
  );
}
