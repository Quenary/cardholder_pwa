import { HttpClient } from '@angular/common/http';
import { inject, Injectable, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';

export interface IHolder {
  id: number;
  name: string;
}

const SELECTED = 'selected_holder';
const COLORS = [
  '#1565c0',
  '#c62828',
  '#2e7d32',
  '#6a1b9a',
  '#ad1457',
  '#00695c',
  '#d84315',
  '#4527a0',
];

export const holderColor = (id: number): string => COLORS[id % COLORS.length];

/** People cards belong to, and whose cards this device is showing. */
@Injectable({ providedIn: 'root' })
export class HoldersService {
  private readonly http = inject(HttpClient);

  readonly holders = signal<IHolder[]>([]);
  /** null shows everybody's cards. */
  readonly selectedId = signal<number | null>(
    Number(localStorage.getItem(SELECTED)) || null,
  );

  load(): void {
    this.http.get<IHolder[]>('/api/holders').subscribe({
      next: (holders) => {
        this.holders.set(holders);
        const selected = this.selectedId();
        if (selected && !holders.some((h) => h.id === selected)) {
          this.select(null);
        }
      },
      error: () => undefined,
    });
  }

  select(id: number | null): void {
    this.selectedId.set(id);
    if (id) {
      localStorage.setItem(SELECTED, String(id));
    } else {
      localStorage.removeItem(SELECTED);
    }
  }

  add(name: string): Observable<IHolder> {
    return this.http
      .post<IHolder>('/api/holders', { name })
      .pipe(tap(() => this.load()));
  }

  rename(id: number, name: string): Observable<IHolder> {
    return this.http
      .put<IHolder>(`/api/holders/${id}`, { name })
      .pipe(tap(() => this.load()));
  }

  remove(id: number): Observable<unknown> {
    return this.http.delete(`/api/holders/${id}`).pipe(tap(() => this.load()));
  }
}
