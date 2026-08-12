import type { CalendarEvent } from './types';

export interface GridCell {
  date: Date;
  inMonth: boolean;
}

/** Monday-first month grid, always 6 rows (42 cells) for stable layout. */
export function buildGrid(year: number, month: number): GridCell[] {
  const first = new Date(year, month - 1, 1);
  const startDow = (first.getDay() + 6) % 7; // Monday = 0
  const start = new Date(year, month - 1, 1 - startDow);
  const cells: GridCell[] = [];
  for (let i = 0; i < 42; i++) {
    const date = new Date(start);
    date.setDate(start.getDate() + i);
    cells.push({ date, inMonth: date.getMonth() === month - 1 });
  }
  return cells;
}

export function chipColor(kind: CalendarEvent['kind']): string {
  switch (kind) {
    case 'registration':
      return 'chip-dot--reg';
    case 'submission':
      return 'chip-dot--sub';
    default:
      return 'chip-dot--start';
  }
}