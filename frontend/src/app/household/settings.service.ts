import { Injectable, signal } from '@angular/core';

export type TLogoEngine = 'logodev' | 'wikimedia';

export type TTheme = 'auto' | 'light' | 'dark';

export const RADII = [250, 500, 1000, 2000];
/** Limits of a distance typed by hand, in metres (the server has the same). */
export const MIN_RADIUS = 50;
export const MAX_RADIUS = 3000;

/** Preferences of this device. */
@Injectable({ providedIn: 'root' })
export class HouseholdSettingsService {
  readonly radius = signal<number>(
    Number(localStorage.getItem('nearby_radius')) || 1000,
  );
  readonly logoEngine = signal<TLogoEngine>(
    localStorage.getItem('logo_engine') === 'wikimedia'
      ? 'wikimedia'
      : 'logodev',
  );

  readonly theme = signal<TTheme>(
    (localStorage.getItem('theme') as TTheme | null) ?? 'auto',
  );

  /** Favorites also stay in their place among the other cards. */
  readonly keepFavorites = signal<boolean>(
    localStorage.getItem('favorites_everywhere') !== 'no',
  );

  setKeepFavorites(value: boolean): void {
    this.keepFavorites.set(value);
    localStorage.setItem('favorites_everywhere', value ? 'yes' : 'no');
  }

  constructor() {
    this.applyTheme(this.theme());
  }

  setTheme(value: TTheme): void {
    this.theme.set(value);
    localStorage.setItem('theme', value);
    this.applyTheme(value);
  }

  /** The stylesheet and the browser bar follow the choice. */
  private applyTheme(value: TTheme): void {
    document.documentElement.dataset['theme'] = value;
    document
      .querySelectorAll<HTMLMetaElement>('meta[name="theme-color"]')
      .forEach((meta) => {
        const dark = value === 'auto' ? meta.media.includes('dark') : null;
        meta.content = (dark ?? value === 'dark') ? '#000000' : '#ffffff';
      });
  }

  setRadius(value: number): void {
    this.radius.set(value);
    localStorage.setItem('nearby_radius', String(value));
  }

  setLogoEngine(value: TLogoEngine): void {
    this.logoEngine.set(value);
    localStorage.setItem('logo_engine', value);
  }
}
