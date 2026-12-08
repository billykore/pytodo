import { itemsLeft } from '../format.js';

export const FILTERS = [
  ['all', 'All'],
  ['active', 'Active'],
  ['completed', 'Completed'],
];

/**
 * Remaining count and the All / Active / Completed view switch.
 * @param {{remaining: number, filter: string, onFilter: (filter: string) => void}} props
 */
export default function FilterBar({ remaining, filter, onFilter }) {
  return (
    <div className="toolbar">
      <span className="count" aria-live="polite">
        {itemsLeft(remaining)}
      </span>
      <div className="filters" role="group" aria-label="Filter todos">
        {FILTERS.map(([value, label]) => (
          <button
            key={value}
            type="button"
            className="btn"
            aria-pressed={filter === value}
            onClick={() => onFilter(value)}
          >
            {label}
          </button>
        ))}
      </div>
    </div>
  );
}
