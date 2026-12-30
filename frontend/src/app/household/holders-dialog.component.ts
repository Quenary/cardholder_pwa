import { Component, inject, signal } from '@angular/core';
import { MatButton, MatIconButton } from '@angular/material/button';
import {
  MatDialogActions,
  MatDialogClose,
  MatDialogContent,
  MatDialogTitle,
} from '@angular/material/dialog';
import { MatIcon } from '@angular/material/icon';
import { TranslatePipe } from '@ngx-translate/core';
import { SnackService } from '../core/services/snack.service';
import { holderColor, HoldersService, IHolder } from './holders.service';

@Component({
  selector: 'app-holders-dialog',
  imports: [
    MatButton,
    MatIconButton,
    MatIcon,
    MatDialogTitle,
    MatDialogContent,
    MatDialogActions,
    MatDialogClose,
    TranslatePipe,
  ],
  template: `
    <h2 mat-dialog-title>{{ 'HOUSEHOLD.MANAGE' | translate }}</h2>
    <mat-dialog-content>
      @for (holder of holders.holders(); track holder.id) {
        <div class="row">
          <mat-icon [style.color]="color(holder.id)">account_circle</mat-icon>
          <input
            #name
            [value]="holder.name"
            maxlength="40"
            (change)="rename(holder, name.value)" />
          <button
            mat-icon-button
            type="button"
            [attr.aria-label]="'GENERAL.DELETE' | translate"
            (click)="confirming() === holder.id
              ? remove(holder.id)
              : confirming.set(holder.id)">
            <mat-icon [class.warn]="confirming() === holder.id">{{
              confirming() === holder.id ? 'delete_forever' : 'delete'
            }}</mat-icon>
          </button>
        </div>
      }
      <form
        class="row"
        (submit)="$event.preventDefault(); add(newName)">
        <mat-icon>person_add</mat-icon>
        <input
          #newName
          maxlength="40"
          [placeholder]="'HOUSEHOLD.NEW' | translate" />
        <button
          mat-icon-button
          type="submit">
          <mat-icon>add</mat-icon>
        </button>
      </form>
      <p>{{ 'HOUSEHOLD.HINT' | translate }}</p>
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
    .row {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 8px;
    }
    input {
      flex: 1;
      min-width: 0;
      padding: 10px 12px;
      font-size: 16px;
      border: 1px solid var(--mat-sys-outline-variant);
      border-radius: 10px;
      background: transparent;
      color: inherit;
    }
    .warn {
      color: var(--mat-sys-error);
    }
    p {
      font: var(--mat-sys-body-small);
    }
  `,
})
export class HoldersDialogComponent {
  protected readonly holders = inject(HoldersService);
  private readonly snack = inject(SnackService);
  protected readonly color = holderColor;
  /** Deleting takes a second tap on the same row. */
  protected readonly confirming = signal<number | null>(null);

  protected add(input: HTMLInputElement): void {
    const name = input.value.trim();
    if (!name) return;
    this.holders.add(name).subscribe({
      next: () => (input.value = ''),
      error: (error) => this.snack.error(error),
    });
  }

  protected rename(holder: IHolder, value: string): void {
    const name = value.trim();
    if (!name || name === holder.name) return;
    this.holders
      .rename(holder.id, name)
      .subscribe({ error: (error) => this.snack.error(error) });
  }

  protected remove(id: number): void {
    this.holders
      .remove(id)
      .subscribe({ error: (error) => this.snack.error(error) });
  }
}
