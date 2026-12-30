import { Component, computed, inject } from '@angular/core';
import { MatDialog } from '@angular/material/dialog';
import { MatIcon } from '@angular/material/icon';
import { MatMenu, MatMenuItem, MatMenuTrigger } from '@angular/material/menu';
import { TranslatePipe } from '@ngx-translate/core';
import { holderColor, HoldersService } from './holders.service';
import { HoldersDialogComponent } from './holders-dialog.component';
import { ExportService } from './export.service';
import { ImportService } from './import.service';
import { HouseholdSettingsDialogComponent } from './settings-dialog.component';

/** Account-like switcher in the top right corner: a filter, not a login. */
import { openPhotoBulk } from './open-photo-bulk';

@Component({
  selector: 'app-holder-menu',
  imports: [MatIcon, MatMenu, MatMenuItem, MatMenuTrigger, TranslatePipe],
  template: `
    <button
      type="button"
      class="chip"
      [matMenuTriggerFor]="menu">
      <span
        class="avatar"
        [style.background]="selected() ? color(selected()!.id) : null">
        @if (selected(); as holder) {
          {{ holder.name.charAt(0).toUpperCase() }}
        } @else {
          <mat-icon>group</mat-icon>
        }
      </span>
      <span class="name">{{
        selected()?.name ?? ('HOUSEHOLD.EVERYONE' | translate)
      }}</span>
      <mat-icon>arrow_drop_down</mat-icon>
    </button>
    <mat-menu
      #menu="matMenu"
      xPosition="before">
      <button
        mat-menu-item
        (click)="holders.select(null)">
        <mat-icon>{{ selected() ? 'group' : 'check' }}</mat-icon>
        <span>{{ 'HOUSEHOLD.EVERYONE' | translate }}</span>
      </button>
      @for (holder of holders.holders(); track holder.id) {
        <button
          mat-menu-item
          (click)="holders.select(holder.id)">
          <mat-icon [style.color]="color(holder.id)">{{
            holder.id === holders.selectedId() ? 'check' : 'account_circle'
          }}</mat-icon>
          <span>{{ holder.name }}</span>
        </button>
      }
      <button
        mat-menu-item
        (click)="manage()">
        <mat-icon>edit</mat-icon>
        <span>{{ 'HOUSEHOLD.MANAGE' | translate }}</span>
      </button>
      <button
        mat-menu-item
        (click)="openSettings()">
        <mat-icon>settings</mat-icon>
        <span>{{ 'HOUSEHOLD.SETTINGS' | translate }}</span>
      </button>
      <button
        mat-menu-item
        (click)="photoCards()">
        <mat-icon>add_photo_alternate</mat-icon>
        <span>{{ 'HOUSEHOLD.BULK_PHOTOS' | translate }}</span>
      </button>
      <button
        mat-menu-item
        (click)="importFile.click()">
        <mat-icon>upload_file</mat-icon>
        <span>{{ 'HOUSEHOLD.IMPORT' | translate }}</span>
      </button>
      <button
        mat-menu-item
        (click)="exporter.download('csv')">
        <mat-icon>download</mat-icon>
        <span>{{ 'HOUSEHOLD.EXPORT' | translate }} CSV</span>
      </button>
      <button
        mat-menu-item
        (click)="exporter.download('json')">
        <mat-icon>download</mat-icon>
        <span>{{ 'HOUSEHOLD.EXPORT' | translate }} JSON</span>
      </button>
    </mat-menu>
    <!-- Outside the menu: closing it must not destroy the input. -->
    <input
      #importFile
      type="file"
      accept=".zip,.csv,.json,.pdf,application/zip,text/csv,application/json,application/pdf"
      hidden
      (change)="importer.upload(importFile)" />
  `,
  styles: `
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 4px 4px 4px 6px;
      border: 1px solid var(--mat-sys-outline-variant);
      border-radius: 999px;
      background: var(--mat-sys-surface-container);
      color: var(--mat-sys-on-surface);
      font: var(--mat-sys-label-large);
      cursor: pointer;
    }
    .avatar {
      display: grid;
      place-items: center;
      width: 30px;
      height: 30px;
      border-radius: 50%;
      background: var(--mat-sys-primary);
      color: #fff;
      mat-icon {
        font-size: 18px;
        width: 18px;
        height: 18px;
      }
    }
    .name {
      max-width: 120px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  `,
})
export class HolderMenuComponent {
  protected readonly holders = inject(HoldersService);
  private readonly dialog = inject(MatDialog);
  protected readonly color = holderColor;
  protected readonly selected = computed(
    () =>
      this.holders.holders().find((h) => h.id === this.holders.selectedId()) ??
      null,
  );

  protected readonly exporter = inject(ExportService);
  protected readonly importer = inject(ImportService);

  protected openSettings(): void {
    this.dialog.open(HouseholdSettingsDialogComponent, {
      width: 'min(440px, calc(100% - 32px))',
    });
  }

  protected manage(): void {
    this.dialog.open(HoldersDialogComponent, {
      width: 'min(440px, calc(100% - 32px))',
    });
  }

  protected photoCards(): void {
    openPhotoBulk(this.dialog);
  }
}
