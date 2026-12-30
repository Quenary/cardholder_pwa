import { HttpClient } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { MatButton } from '@angular/material/button';
import { MatCheckbox } from '@angular/material/checkbox';
import {
  MatDialogActions,
  MatDialogClose,
  MatDialogContent,
  MatDialogTitle,
} from '@angular/material/dialog';
import { Store } from '@ngrx/store';
import { TranslatePipe } from '@ngx-translate/core';
import { firstValueFrom } from 'rxjs';
import { ICard } from '../entities/cards/cards-interface';
import { CardsActions } from '../entities/cards/state/cards.actions';
import { SnackService } from '../core/services/snack.service';
import { CardPhotosComponent } from './card-photos.component';
import { HoldersService } from './holders.service';

const BASE = '/api/card-duplicates';
const headers = { 'ngsw-bypass': 'true' };

interface IGroupResponse {
  kind: 'code' | 'name';
  cards: ICard[];
}

interface IChoice {
  card: ICard;
  /** Same code: whether this card stays. */
  keep: boolean;
  /** Same name: the name it would get. */
  name: string;
}

interface IGroup {
  id: number;
  kind: 'code' | 'name';
  cards: IChoice[];
}

/** Cards saved twice, side by side: choose which to keep, like copied files. */
@Component({
  selector: 'app-duplicates-dialog',
  imports: [
    CardPhotosComponent,
    MatButton,
    MatCheckbox,
    MatDialogTitle,
    MatDialogContent,
    MatDialogActions,
    MatDialogClose,
    TranslatePipe,
  ],
  template: `
    <h2 mat-dialog-title>{{ 'HOUSEHOLD.DUPLICATES' | translate }}</h2>
    <mat-dialog-content>
      @if (groups() === null) {
        <p>{{ 'HOUSEHOLD.DUPLICATES_SEARCHING' | translate }}</p>
      } @else if (!groups().length) {
        <p>{{ 'HOUSEHOLD.DUPLICATES_NONE' | translate }}</p>
      }
      @for (group of groups(); track group.id) {
        <section>
          <h3>
            {{
              (group.kind === 'code'
                ? 'HOUSEHOLD.DUPLICATES_CODE'
                : 'HOUSEHOLD.DUPLICATES_NAME'
              ) | translate
            }}
          </h3>
          <div class="side">
            @for (choice of group.cards; track choice.card.id) {
              <article [class.dropped]="!choice.keep">
                @if (group.kind === 'code') {
                  <mat-checkbox
                    [checked]="choice.keep"
                    (change)="
                      patch(group.id, choice.card.id, { keep: $event.checked })
                    ">
                    {{ 'HOUSEHOLD.DUPLICATES_KEEP' | translate }}
                  </mat-checkbox>
                  <b>{{ choice.card.name }}</b>
                } @else {
                  <input
                    [value]="choice.name"
                    [attr.aria-label]="'CARDS.CARD.NAME' | translate"
                    maxlength="200"
                    (input)="rename(group.id, choice.card.id, $event)" />
                }
                <span>{{ choice.card.code }}</span>
                @if (holderName(choice.card.holder_id); as holder) {
                  <span>{{ holder }}</span>
                }
                @if (choice.card.is_favorite) {
                  <span>♥</span>
                }
                @if (choice.card.notes) {
                  <span class="note">{{ choice.card.notes }}</span>
                }
                <span class="note">
                  {{ choice.card.created_at.slice(0, 10) }}
                </span>
                <app-card-photos
                  [cardId]="choice.card.id"
                  [caption]="choice.card.name + ' · ' + choice.card.code" />
              </article>
            }
          </div>
          @if (group.kind === 'name') {
            <button
              mat-stroked-button
              type="button"
              [disabled]="busy()"
              (click)="applyNames(group)">
              {{ 'HOUSEHOLD.DUPLICATES_RENAME' | translate }}
            </button>
          }
        </section>
      }
      @if (toRemove()) {
        <mat-checkbox
          [checked]="fill()"
          (change)="fill.set($event.checked)">
          {{ 'HOUSEHOLD.DUPLICATES_FILL' | translate }}
        </mat-checkbox>
      }
    </mat-dialog-content>
    <mat-dialog-actions align="end">
      <button
        mat-button
        mat-dialog-close
        type="button">
        {{ 'GENERAL.CLOSE' | translate }}
      </button>
      @if (toRemove()) {
        <button
          mat-flat-button
          type="button"
          [disabled]="busy()"
          (click)="merge()">
          {{
            (armed() ? 'HOUSEHOLD.DUPLICATES_CONFIRM' : 'HOUSEHOLD.DUPLICATES_FIX')
              | translate: { count: toRemove() }
          }}
        </button>
      }
    </mat-dialog-actions>
  `,
  styles: `
    section {
      margin-bottom: 24px;
    }
    h3 {
      font-size: 14px;
    }
    .side {
      display: flex;
      gap: 8px;
      overflow-x: auto;
      margin-bottom: 8px;
    }
    article {
      display: flex;
      flex: 1 0 150px;
      flex-direction: column;
      gap: 4px;
      padding: 10px;
      border: 1px solid var(--mat-sys-outline-variant);
      border-radius: 12px;
      overflow-wrap: anywhere;
    }
    article.dropped {
      opacity: 0.55;
    }
    .note {
      font-size: 12px;
      opacity: 0.8;
    }
    input {
      font-size: 16px;
      padding: 6px;
      width: 100%;
      box-sizing: border-box;
      color: inherit;
      background: transparent;
      border: 1px solid var(--mat-sys-outline-variant);
      border-radius: 6px;
    }
  `,
})
export class DuplicatesDialogComponent {
  private readonly httpClient = inject(HttpClient);
  private readonly store = inject(Store);
  private readonly snackService = inject(SnackService);
  private readonly holdersService = inject(HoldersService);

  protected readonly groups = signal<IGroup[] | null>(null);
  protected readonly busy = signal(false);
  protected readonly fill = signal(true);
  /** Deleting takes a second tap. */
  protected readonly armed = signal(false);
  protected readonly toRemove = computed(() =>
    this.sets().reduce((total, set) => total + set.remove_ids.length, 0),
  );
  /** A group with nothing ticked is left alone. */
  private readonly sets = computed(() =>
    (this.groups() ?? [])
      .filter((group) => group.kind === 'code')
      .map((group) => ({
        keep_id: group.cards.find((c) => c.keep)?.card.id,
        remove_ids: group.cards.filter((c) => !c.keep).map((c) => c.card.id),
      }))
      .filter((set) => set.keep_id && set.remove_ids.length),
  );

  constructor() {
    this.load();
  }

  protected holderName(id: number | null | undefined): string {
    return this.holdersService.holders().find((h) => h.id === id)?.name ?? '';
  }

  protected patch(
    groupId: number,
    cardId: number,
    change: Partial<IChoice>,
  ): void {
    this.armed.set(false);
    this.groups.update((groups) =>
      groups.map((group) =>
        group.id !== groupId
          ? group
          : {
              ...group,
              cards: group.cards.map((c) =>
                c.card.id === cardId ? { ...c, ...change } : c,
              ),
            },
      ),
    );
  }

  protected rename(groupId: number, cardId: number, event: Event): void {
    const name = (event.target as HTMLInputElement).value;
    this.patch(groupId, cardId, { name });
  }

  protected applyNames(group: IGroup): void {
    const names = group.cards
      .map((c) => ({ id: c.card.id, name: c.name.trim() }))
      .filter((n) => n.name);
    void this.send(`${BASE}/rename`, [{ names }]);
  }

  protected merge(): void {
    if (!this.armed()) {
      this.armed.set(true);
      return;
    }
    void this.send(
      `${BASE}/merge`,
      this.sets().map((set) => ({ ...set, fill: this.fill() })),
    );
  }

  private async send(url: string, bodies: object[]): Promise<void> {
    this.busy.set(true);
    this.armed.set(false);
    try {
      for (const body of bodies) {
        await firstValueFrom(this.httpClient.post(url, body, { headers }));
      }
    } catch (error) {
      this.snackService.error(error);
    }
    await this.load();
    this.store.dispatch(CardsActions.list());
    this.busy.set(false);
  }

  private async load(): Promise<void> {
    try {
      const groups = await firstValueFrom(
        this.httpClient.get<IGroupResponse[]>(BASE, { headers }),
      );
      this.groups.set(
        groups.map((group, id) => ({
          id,
          kind: group.kind,
          cards: group.cards.map((card, i) => ({
            card,
            // The server lists the most complete card first.
            keep: group.kind === 'name' || i === 0,
            name: `${card.name} ${i + 1}`,
          })),
        })),
      );
    } catch (error) {
      this.groups.set([]);
      this.snackService.error(error);
    }
  }
}
