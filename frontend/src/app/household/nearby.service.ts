import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Injectable, signal } from '@angular/core';
import { HouseholdSettingsService } from './settings.service';

export interface INearbyCard {
  card_id: number;
  shop: string;
  distance: number;
}

export type TLocationState = 'unknown' | 'on' | 'denied' | 'failed';

const REFRESH_MS = 60_000;
/** Indoors the first fix, or a busy map server, often need a second try. */
const RETRY_MS = [3_000, 15_000];

/** Cards whose shop is close to this device. */
@Injectable({ providedIn: 'root' })
export class NearbyService {
  private readonly http = inject(HttpClient);
  private readonly settings = inject(HouseholdSettingsService);
  private lastAsked = 0;
  private attempt = 0;
  private retry: ReturnType<typeof setTimeout> | null = null;

  readonly cards = signal<INearbyCard[]>([]);
  readonly state = signal<TLocationState>('unknown');
  readonly searching = signal(false);

  refresh(force = false): void {
    if (!('geolocation' in navigator)) return;
    if (!force && Date.now() - this.lastAsked < REFRESH_MS) return;
    if (force) this.cards.set([]);
    this.attempt = 0;
    this.ask();
  }

  private ask(): void {
    if (this.retry) clearTimeout(this.retry);
    this.retry = null;
    this.lastAsked = Date.now();
    this.searching.set(true);
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        const params = new HttpParams()
          .set('lat', coords.latitude.toFixed(5))
          .set('lon', coords.longitude.toFixed(5))
          .set('radius', this.settings.radius());
        this.http.get<INearbyCard[]>('/api/nearby', { params }).subscribe({
          next: (cards) => {
            this.cards.set(cards);
            this.state.set('on');
            this.searching.set(false);
          },
          error: () => this.failed(),
        });
      },
      (error) => {
        if (error.code !== error.PERMISSION_DENIED) return this.failed();
        this.lastAsked = 0;
        this.searching.set(false);
        this.state.set('denied');
        this.cards.set([]);
      },
      // A position of a few minutes ago is good enough to find a shop.
      { enableHighAccuracy: false, timeout: 20_000, maximumAge: 300_000 },
    );
  }

  private failed(): void {
    this.lastAsked = 0;
    const delay = RETRY_MS[this.attempt++];
    if (delay) {
      this.retry = setTimeout(() => this.ask(), delay);
      return;
    }
    this.searching.set(false);
    this.state.set('failed');
  }
}
