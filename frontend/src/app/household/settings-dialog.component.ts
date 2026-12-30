import { HttpClient } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { Store } from '@ngrx/store';
import { SnackService } from '../core/services/snack.service';
import { CardsActions } from '../entities/cards/state/cards.actions';
import { MatButton } from '@angular/material/button';
import {
  MatDialogActions,
  MatDialogClose,
  MatDialogContent,
  MatDialogTitle,
  MatDialog,
} from '@angular/material/dialog';
import { TranslatePipe } from '@ngx-translate/core';
import { LogosDialogComponent } from './logos-dialog.component';
import { CardPhotosService, IPhotoKeep } from './card-photos.service';
import { openDuplicates } from './open-duplicates';
import { openPhotoBulk } from './open-photo-bulk';
import { NearbyService } from './nearby.service';
import {
  HouseholdSettingsService,
  MAX_RADIUS,
  MIN_RADIUS,
  RADII,
  TLogoEngine,
  TTheme,
} from './settings.service';

const KEEP_CHOICES = [0, 7, 30, 90, 365, -1];

@Component({
  selector: 'app-household-settings',
  imports: [
    MatButton,
    MatDialogTitle,
    MatDialogContent,
    MatDialogActions,
    MatDialogClose,
    TranslatePipe,
  ],
  template: `
    <h2 mat-dialog-title>{{ 'HOUSEHOLD.SETTINGS' | translate }}</h2>
    <mat-dialog-content>
      <label>
        {{ 'HOUSEHOLD.THEME' | translate }}
        <select
          #theme
          (change)="setTheme(theme.value)">
          @for (value of themes; track value) {
            <option
              [value]="value"
              [selected]="value === settings.theme()">
              {{ 'HOUSEHOLD.THEME_' + value | translate }}
            </option>
          }
        </select>
      </label>
      <label>
        {{ 'HOUSEHOLD.RADIUS' | translate }}
        <select
          #radius
          (change)="pickRadius(radius.value)">
          @for (value of radii; track value) {
            <option
              [value]="value"
              [selected]="!custom() && value === settings.radius()">
              {{ value < 1000 ? value + ' m' : value / 1000 + ' km' }}
            </option>
          }
          <option
            value="custom"
            [selected]="custom()">
            {{ 'HOUSEHOLD.RADIUS_CUSTOM' | translate }}
          </option>
        </select>
      </label>
      @if (custom()) {
        <label>
          {{
            'HOUSEHOLD.RADIUS_METRES'
              | translate: { min: minRadius, max: maxRadius }
          }}
          <input
            #metres
            type="number"
            inputmode="numeric"
            [min]="minRadius"
            [max]="maxRadius"
            step="50"
            [value]="settings.radius()"
            (change)="typeRadius(metres)" />
        </label>
      }
      @if (photoKeep(); as photos) {
        <label>
          {{ 'HOUSEHOLD.KEEP_PHOTOS' | translate }}
          <select
            #retention
            (change)="pickKeep(retention.value)">
            @for (value of keepChoices; track value) {
              <option
                [value]="value"
                [selected]="!customKeep() && value === photos.days">
                @if (value === 0) {
                  {{ 'HOUSEHOLD.KEEP_NONE' | translate }}
                } @else if (value === -1) {
                  {{ 'HOUSEHOLD.KEEP_FOREVER' | translate }}
                } @else {
                  {{ 'HOUSEHOLD.KEEP_DAYS' | translate: { days: value } }}
                }
              </option>
            }
            <option
              value="custom"
              [selected]="customKeep()">
              {{ 'HOUSEHOLD.KEEP_CUSTOM' | translate }}
            </option>
          </select>
        </label>
        @if (customKeep()) {
          <label>
            {{ 'HOUSEHOLD.KEEP_CUSTOM_DAYS' | translate }}
            <input
              #days
              type="number"
              inputmode="numeric"
              min="0"
              max="36500"
              [value]="photos.days > 0 ? photos.days : 30"
              (change)="setKeep(+days.value)" />
          </label>
        }
        <button
          mat-stroked-button
          type="button"
          [disabled]="!photos.count"
          (click)="deletePhotos()">
          {{
            (deleteArmed()
              ? 'HOUSEHOLD.DELETE_PHOTOS_CONFIRM'
              : 'HOUSEHOLD.DELETE_PHOTOS'
            ) | translate
          }}
        </button>
        <p>
          {{ 'HOUSEHOLD.PHOTOS_STORED' | translate: { count: photos.count } }}
        </p>
      }
      <button
        mat-stroked-button
        type="button"
        (click)="findDuplicates()">
        {{ 'HOUSEHOLD.DUPLICATES_FIND' | translate }}
      </button>
      <button
        mat-stroked-button
        type="button"
        (click)="photoCards()">
        {{ 'HOUSEHOLD.BULK_PHOTOS' | translate }}
      </button>
      <label class="check">
        <input
          #keep
          type="checkbox"
          [checked]="settings.keepFavorites()"
          (change)="settings.setKeepFavorites(keep.checked)" />
        {{ 'HOUSEHOLD.FAVORITES_KEEP' | translate }}
      </label>
      <label>
        {{ 'HOUSEHOLD.ENGINE' | translate }}
        <select
          #engine
          (change)="setEngine(engine.value)">
          <option
            value="logodev"
            [selected]="settings.logoEngine() === 'logodev'">
            Logo.dev
          </option>
          <option
            value="wikimedia"
            [selected]="settings.logoEngine() === 'wikimedia'">
            Wikimedia Commons
          </option>
        </select>
      </label>
      <button
        mat-stroked-button
        type="button"
        (click)="manageLogos()">
        {{ 'HOUSEHOLD.LOGOS' | translate }}
      </button>
      <button
        mat-stroked-button
        type="button"
        (click)="reload()">
        {{ 'HOUSEHOLD.RELOAD' | translate }}
      </button>
      <p>{{ 'HOUSEHOLD.RELOAD_HINT' | translate }}</p>
      @if (pending()) {
        <p>{{ 'HOUSEHOLD.PENDING' | translate: { count: pending() } }}</p>
      }
    </mat-dialog-content>
    <mat-dialog-actions align="end">
      <button
        mat-button
        mat-dialog-close>
        {{ 'GENERAL.CLOSE' | translate }}
      </button>
    </mat-dialog-actions>
  `,
  styles: `
    label {
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-bottom: 16px;
    }
    .check {
      flex-direction: row;
      align-items: center;
      gap: 10px;

      input {
        width: 20px;
        height: 20px;
        flex-shrink: 0;
      }
    }
    select,
    input:not([type='checkbox']) {
      padding: 12px;
      font-size: 16px;
      border: 1px solid var(--mat-sys-outline-variant);
      border-radius: 12px;
      background: var(--mat-sys-surface);
      color: var(--mat-sys-on-surface);
    }
  `,
})
export class HouseholdSettingsDialogComponent {
  protected readonly settings = inject(HouseholdSettingsService);
  private readonly nearby = inject(NearbyService);
  protected readonly radii = RADII;
  protected readonly minRadius = MIN_RADIUS;
  protected readonly maxRadius = MAX_RADIUS;
  protected readonly themes: TTheme[] = ['auto', 'light', 'dark'];
  protected readonly pending = signal(0);
  private readonly cardPhotos = inject(CardPhotosService);
  protected readonly keepChoices = KEEP_CHOICES;
  protected readonly photoKeep = signal<IPhotoKeep | null>(null);
  protected readonly customKeep = signal(false);
  protected readonly deleteArmed = signal(false);
  protected readonly custom = signal(!RADII.includes(this.settings.radius()));
  private readonly http = inject(HttpClient);
  private readonly store = inject(Store);
  private readonly snack = inject(SnackService);

  protected photoCards(): void {
    openPhotoBulk(this.dialog);
  }

  protected findDuplicates(): void {
    openDuplicates(this.dialog);
  }

  protected manageLogos(): void {
    this.dialog.open(LogosDialogComponent, {
      width: 'min(480px, calc(100% - 24px))',
    });
  }

  private readonly dialog = inject(MatDialog);

  constructor() {
    this.status();
    this.cardPhotos.settings().subscribe({
      next: (keep) => {
        this.photoKeep.set(keep);
        this.customKeep.set(!KEEP_CHOICES.includes(keep.days));
      },
      error: () => this.photoKeep.set(null),
    });
  }

  protected pickKeep(value: string): void {
    this.customKeep.set(value === 'custom');
    if (value !== 'custom') this.setKeep(+value);
  }

  protected setKeep(days: number): void {
    const whole = Math.round(days);
    if (!Number.isFinite(whole) || whole < -1 || whole > 36500) return;
    this.cardPhotos.setKeep(whole).subscribe({
      next: (keep) => this.photoKeep.set(keep),
      error: (error) => this.snack.error(error),
    });
  }

  /** The second tap deletes. */
  protected deletePhotos(): void {
    if (!this.deleteArmed()) {
      this.deleteArmed.set(true);
      return;
    }
    this.deleteArmed.set(false);
    this.cardPhotos.removeAll().subscribe({
      next: (keep) => this.photoKeep.set(keep),
      error: (error) => this.snack.error(error),
    });
  }

  private status(): void {
    this.http.get<{ pending: number }>('/api/brands/status').subscribe({
      next: ({ pending }) => this.pending.set(pending),
      error: () => this.pending.set(0),
    });
  }

  protected reload(): void {
    this.http.post<{ pending: number }>('/api/brands/reload', {}).subscribe({
      next: ({ pending }) => {
        this.pending.set(pending);
        // The server fetches them one by one: look again in a while.
        setTimeout(() => {
          this.store.dispatch(CardsActions.list());
          this.status();
        }, 8000);
      },
      error: (error) => this.snack.error(error),
    });
  }

  protected pickRadius(value: string): void {
    this.custom.set(value === 'custom');
    if (value !== 'custom') this.setRadius(+value);
  }

  protected typeRadius(input: HTMLInputElement): void {
    const typed = Math.round(Number(input.value)) || this.settings.radius();
    const value = Math.min(MAX_RADIUS, Math.max(MIN_RADIUS, typed));
    input.value = String(value);
    this.setRadius(value);
  }

  private setRadius(value: number): void {
    this.settings.setRadius(value);
    this.nearby.refresh(true);
  }

  protected setTheme(value: string): void {
    this.settings.setTheme(value as TTheme);
  }

  protected setEngine(value: string): void {
    this.settings.setLogoEngine(value as TLogoEngine);
  }
}
