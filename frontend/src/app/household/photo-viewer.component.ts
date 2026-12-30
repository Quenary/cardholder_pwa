import { Component, inject, signal } from '@angular/core';
import { MatIconButton } from '@angular/material/button';
import {
  MAT_DIALOG_DATA,
  MatDialog,
  MatDialogRef,
} from '@angular/material/dialog';
import { MatIcon } from '@angular/material/icon';
import { SafeUrl } from '@angular/platform-browser';
import { TranslatePipe } from '@ngx-translate/core';

export interface IPhotoViewerData {
  src: SafeUrl | string;
  /** What was typed or read, to compare with the picture. */
  caption?: string;
  canDelete?: boolean;
}

/** A photo over the whole screen; a tap zooms in, to read the small print. */
@Component({
  selector: 'app-photo-viewer',
  imports: [MatIcon, MatIconButton, TranslatePipe],
  template: `
    <div class="bar">
      @if (data.canDelete) {
        <button
          mat-icon-button
          type="button"
          [class.armed]="armed()"
          [attr.aria-label]="'HOUSEHOLD.PHOTO_DELETE' | translate"
          (click)="remove()">
          <mat-icon>{{ armed() ? 'delete_forever' : 'delete' }}</mat-icon>
        </button>
      }
      <span role="status">
        {{ armed() ? ('HOUSEHOLD.PHOTO_DELETE_CONFIRM' | translate) : '' }}
      </span>
      <button
        mat-icon-button
        type="button"
        [attr.aria-label]="'GENERAL.CLOSE' | translate"
        (click)="ref.close()">
        <mat-icon>close</mat-icon>
      </button>
    </div>
    <div class="stage">
      <button
        type="button"
        class="picture"
        [class.zoomed]="zoomed()"
        [attr.aria-label]="'HOUSEHOLD.PHOTO_ENLARGE' | translate"
        [attr.aria-pressed]="zoomed()"
        (click)="zoomed.set(!zoomed())">
        <img
          [src]="data.src"
          alt="" />
      </button>
    </div>
    @if (data.caption) {
      <p class="caption">{{ data.caption }}</p>
    }
  `,
  styles: `
    :host {
      display: flex;
      flex-direction: column;
      height: 100%;
      background: #000;
      color: #fff;
    }
    .bar {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: calc(8px + env(safe-area-inset-top)) 8px 8px;

      span {
        flex: 1;
        text-align: center;
      }
      button {
        color: #fff;
      }
      .armed {
        color: #ff6b6b;
      }
    }
    .stage {
      flex: 1;
      min-height: 0;
      overflow: auto;
    }
    .picture {
      display: block;
      width: 100%;
      height: 100%;
      padding: 0;
      border: 0;
      background: none;
      cursor: zoom-in;

      img {
        width: 100%;
        height: 100%;
        object-fit: contain;
      }

      &.zoomed {
        width: 300%;
        height: auto;
        cursor: zoom-out;

        img {
          height: auto;
        }
      }
    }
    .caption {
      margin: 0;
      padding: 12px 12px calc(12px + env(safe-area-inset-bottom));
      text-align: center;
      font-size: 1.1rem;
      overflow-wrap: anywhere;
    }
  `,
})
export class PhotoViewerComponent {
  protected readonly data = inject<IPhotoViewerData>(MAT_DIALOG_DATA);
  protected readonly ref =
    inject<MatDialogRef<PhotoViewerComponent, 'delete'>>(MatDialogRef);
  protected readonly zoomed = signal(false);
  /** Deleting takes a second tap. */
  protected readonly armed = signal(false);

  protected remove(): void {
    if (this.armed()) this.ref.close('delete');
    else this.armed.set(true);
  }
}

export const openPhoto = (dialog: MatDialog, data: IPhotoViewerData) =>
  dialog.open<PhotoViewerComponent, IPhotoViewerData, 'delete'>(
    PhotoViewerComponent,
    {
      data,
      width: '100vw',
      maxWidth: '100vw',
      height: '100dvh',
      maxHeight: '100dvh',
    },
  );
