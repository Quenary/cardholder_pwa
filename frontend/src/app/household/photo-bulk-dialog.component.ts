import { HttpClient } from '@angular/common/http';
import { Component, computed, DestroyRef, inject, signal } from '@angular/core';
import { MatButton } from '@angular/material/button';
import { MatCheckbox } from '@angular/material/checkbox';
import {
  MatDialogActions,
  MatDialog,
  MatDialogClose,
  MatDialogContent,
  MatDialogRef,
  MatDialogTitle,
} from '@angular/material/dialog';
import { DomSanitizer, SafeUrl } from '@angular/platform-browser';
import { Store } from '@ngrx/store';
import { TranslatePipe } from '@ngx-translate/core';
import { firstValueFrom, timeout, TimeoutError } from 'rxjs';
import { CardApiService } from '../entities/cards/cards-api.service';
import { ICard, ICardBase } from '../entities/cards/cards-interface';
import { CardsActions } from '../entities/cards/state/cards.actions';
import { CardPhotosService } from './card-photos.service';
import { openPhoto } from './photo-viewer.component';
import { HoldersService } from './holders.service';
import { shrink } from './shrink';

const MAX_PHOTOS = 40;

interface IRow {
  id: number;
  url: string;
  preview: SafeUrl | null;
  photo: Blob | null;
  state: 'reading' | 'ready' | 'noCode' | 'duplicate' | 'error' | 'saved';
  include: boolean;
  code: string;
  codeType: string;
  name: string;
  sure: boolean;
}

/** Many photos at once, one card each: read, check, save. */
@Component({
  selector: 'app-photo-bulk-dialog',
  imports: [
    MatButton,
    MatCheckbox,
    MatDialogTitle,
    MatDialogContent,
    MatDialogActions,
    MatDialogClose,
    TranslatePipe,
  ],
  template: `
    <h2 mat-dialog-title>{{ 'HOUSEHOLD.BULK_PHOTOS' | translate }}</h2>
    <mat-dialog-content>
      @if (live()) {
        <div class="camera">
          <video
            #video
            autoplay
            playsinline
            [muted]="true"
            [srcObject]="live()"></video>
          <div
            class="last"
            aria-live="polite">
            @if (last(); as row) {
              <b>{{ rows().length }}</b>
              @if (row.state === 'ready') {
                {{ row.name }} · {{ row.code }}
              } @else {
                {{ 'HOUSEHOLD.BULK_' + row.state | translate }}
              }
            }
          </div>
          <div class="controls">
            <button
              mat-fab
              type="button"
              class="shutter"
              [attr.aria-label]="'HOUSEHOLD.BULK_SHOOT' | translate"
              (click)="capture(video)"></button>
            <button
              mat-button
              type="button"
              (click)="stopCamera()">
              {{ 'HOUSEHOLD.BULK_DONE' | translate }}
            </button>
          </div>
        </div>
      }
      <p>{{ 'HOUSEHOLD.BULK_HINT' | translate }}</p>
      <input
        #input
        type="file"
        accept="image/*"
        multiple
        hidden
        (change)="add(input)" />
      <input
        #camera
        type="file"
        accept="image/*"
        capture="environment"
        hidden
        (change)="add(camera)" />
      <button
        mat-flat-button
        type="button"
        [disabled]="saving()"
        (click)="startCamera(camera)">
        {{ 'HOUSEHOLD.BULK_SHOOT' | translate }}
      </button>
      <button
        mat-stroked-button
        type="button"
        [disabled]="saving()"
        (click)="input.click()">
        {{ 'HOUSEHOLD.BULK_CHOOSE' | translate }}
      </button>
      <label class="holder">
        {{ 'HOUSEHOLD.HOLDER' | translate }}
        <select
          #holder
          (change)="holderId = holder.value ? +holder.value : null">
          <option value="">{{ 'HOUSEHOLD.NOBODY' | translate }}</option>
          @for (person of holders.holders(); track person.id) {
            <option [value]="person.id">{{ person.name }}</option>
          }
        </select>
      </label>
      @for (row of rows(); track row.id) {
        <div class="row">
          <mat-checkbox
            [checked]="row.include"
            [disabled]="!row.code || row.state === 'saved'"
            (change)="patch(row.id, { include: $event.checked })" />
          @if (row.preview) {
            <button
              type="button"
              class="thumb"
              [attr.aria-label]="'HOUSEHOLD.PHOTO_ENLARGE' | translate"
              (click)="view(row)">
              <img
                [src]="row.preview"
                alt="" />
            </button>
          }
          <div class="fields">
            <input
              [value]="row.name"
              [placeholder]="'CARDS.CARD.NAME' | translate"
              [disabled]="row.state === 'saved'"
              [class.unsure]="!row.sure"
              (input)="rename(row.id, $event)" />
            <span>
              @if (row.code) {
                {{ row.codeType }} · {{ row.code }}
              }
              @if (row.state !== 'ready') {
                <b>{{ 'HOUSEHOLD.BULK_' + row.state | translate }}</b>
              }
            </span>
          </div>
        </div>
      }
    </mat-dialog-content>
    <mat-dialog-actions align="end">
      <button
        mat-button
        mat-dialog-close
        type="button">
        {{ 'GENERAL.CLOSE' | translate }}
      </button>
      <button
        mat-flat-button
        type="button"
        [disabled]="busy() || !toSave().length"
        (click)="save()">
        {{ 'HOUSEHOLD.BULK_SAVE' | translate }} ({{ toSave().length }})
      </button>
    </mat-dialog-actions>
  `,
  styles: `
    .camera {
      position: fixed;
      inset: 0;
      z-index: 10;
      display: flex;
      flex-direction: column;
      background: #000;
      color: #fff;
    }
    video {
      flex: 1;
      min-height: 0;
      width: 100%;
      object-fit: contain;
    }
    .last {
      min-height: 24px;
      padding: 6px 12px;
      text-align: center;
      overflow-wrap: anywhere;
    }
    .controls {
      display: flex;
      justify-content: center;
      align-items: center;
      gap: 24px;
      padding: 8px 8px calc(16px + env(safe-area-inset-bottom));
    }
    .controls .shutter {
      width: 72px;
      height: 72px;
      border-radius: 50%;
      border: 4px solid #888;
      background: #fff;
    }
    .controls button:not(.shutter) {
      color: #fff;
    }
    .holder {
      display: block;
      margin-top: 12px;
    }
    button + button {
      margin-left: 8px;
    }
    .row {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-top: 12px;
    }
    .thumb {
      flex-shrink: 0;
      padding: 0;
      border: 0;
      background: none;
      cursor: zoom-in;
    }
    img {
      display: block;
      width: 56px;
      height: 56px;
      object-fit: cover;
      border-radius: 8px;
    }
    .fields {
      display: flex;
      flex-direction: column;
      flex: 1;
      min-width: 0;
      overflow-wrap: anywhere;
      font-size: 12px;
    }
    .fields input {
      font-size: 16px;
      padding: 6px;
      color: inherit;
      background: transparent;
      border: 1px solid var(--mat-sys-outline-variant);
      border-radius: 6px;
    }
    .fields input.unsure {
      border: 2px dashed var(--mat-sys-on-surface);
    }
  `,
})
export class PhotoBulkDialogComponent {
  private readonly http = inject(HttpClient);
  private readonly api = inject(CardApiService);
  private readonly cardPhotos = inject(CardPhotosService);
  private readonly matDialog = inject(MatDialog);
  private readonly store = inject(Store);
  private readonly sanitizer = inject(DomSanitizer);
  private readonly ref = inject(MatDialogRef<PhotoBulkDialogComponent>);
  protected readonly holders = inject(HoldersService);

  protected readonly rows = signal<IRow[]>([]);
  protected readonly saving = signal(false);
  protected readonly busy = computed(
    () => this.saving() || this.rows().some((r) => r.state === 'reading'),
  );
  /** Photos are read one after the other, while new ones are being taken. */
  private queue: Promise<void> = Promise.resolve();
  /** The camera shown inside the window, so photos follow one another. */
  protected readonly live = signal<MediaStream | null>(null);
  protected readonly last = computed(() => this.rows().at(-1));
  protected readonly toSave = computed(() =>
    this.rows().filter(
      (r) => r.include && r.code && r.name.trim() && r.state !== 'saved',
    ),
  );
  protected holderId: number | null = null;
  private nextId = 0;
  private closed = false;

  constructor() {
    inject(DestroyRef).onDestroy(() => {
      this.closed = true;
      this.stopCamera();
      this.rows().forEach((r) => URL.revokeObjectURL(r.url));
    });
  }

  protected view(row: IRow): void {
    openPhoto(this.matDialog, {
      src: row.preview,
      caption: `${row.name} · ${row.code}`,
    });
  }

  protected patch(id: number, change: Partial<IRow>): void {
    this.rows.update((rows) =>
      rows.map((r) => (r.id === id ? { ...r, ...change } : r)),
    );
  }

  protected rename(id: number, event: Event): void {
    const name = (event.target as HTMLInputElement).value;
    this.patch(id, { name, sure: true });
  }

  /** Where the camera cannot be opened, the phone's own camera is used. */
  protected async startCamera(fallback: HTMLInputElement): Promise<void> {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: 'environment',
          width: { ideal: 2560 },
          height: { ideal: 1440 },
        },
      });
      if (this.closed) stream.getTracks().forEach((t) => t.stop());
      else this.live.set(stream);
    } catch {
      fallback.click();
    }
  }

  protected stopCamera(): void {
    this.live()
      ?.getTracks()
      .forEach((t) => t.stop());
    this.live.set(null);
  }

  protected capture(video: HTMLVideoElement): void {
    if (!video.videoWidth || this.rows().length >= MAX_PHOTOS) return;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext('2d').drawImage(video, 0, 0);
    navigator.vibrate?.(30);
    this.enqueue(
      new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.9)),
    );
  }

  protected add(input: HTMLInputElement): void {
    const files = Array.from(input.files ?? []);
    input.value = '';
    const room = Math.max(MAX_PHOTOS - this.rows().length, 0);
    files.slice(0, room).forEach((file) => this.enqueue(shrink(file)));
  }

  /** Each photo starts being read as soon as it is taken. */
  private enqueue(photo: Promise<Blob>): void {
    const id = this.nextId++;
    this.rows.update((rows) => [
      ...rows,
      {
        id,
        url: '',
        preview: null,
        photo: null,
        state: 'reading',
        include: false,
        code: '',
        codeType: '',
        name: '',
        sure: false,
      },
    ]);
    // Only the reduced copy is kept, and only while this window is open.
    const kept = photo.then((blob) => {
      if (this.closed) return blob;
      const url = URL.createObjectURL(blob);
      this.patch(id, {
        url,
        photo: blob,
        preview: this.sanitizer.bypassSecurityTrustUrl(url),
      });
      return blob;
    });
    this.queue = this.queue.then(async () => {
      if (!this.closed) await this.read(await kept, id);
    });
  }

  private async read(photo: Blob, id: number): Promise<void> {
    const form = new FormData();
    form.append('files', photo, 'photo.jpg');
    try {
      const res = await firstValueFrom(
        this.http
          .post<{
            code: string | null;
            code_type: string | null;
            name: string | null;
            name_sure: boolean;
          }>('/api/photos', form)
          .pipe(timeout(45_000)),
      );
      const duplicate = res.code && (await this.exists(res.code, id));
      this.patch(id, {
        code: res.code ?? '',
        codeType: res.code_type ?? '',
        name: res.name ?? '',
        sure: res.name_sure,
        include: !!res.code && !duplicate,
        state: !res.code ? 'noCode' : duplicate ? 'duplicate' : 'ready',
      });
    } catch (error) {
      // Too long to read is as good as unreadable: take another one.
      const state = error instanceof TimeoutError ? 'noCode' : 'error';
      this.patch(id, { state });
    }
  }

  private saved: Promise<ICard[]> | null = null;

  /** Already among the cards, or in another photo of this batch. */
  private async exists(code: string, id: number): Promise<boolean> {
    this.saved ??= firstValueFrom(this.api.list());
    return (
      this.rows().some((r) => r.id !== id && r.code === code) ||
      (await this.saved).some((c) => c.code === code)
    );
  }

  protected async save(): Promise<void> {
    this.saving.set(true);
    for (const row of this.toSave()) {
      const card = {
        code: row.code,
        code_type: row.codeType,
        name: row.name.trim(),
        holder_id: this.holderId,
      } as ICardBase;
      try {
        const created = await firstValueFrom(this.api.create(card));
        // The card is saved even if its photo cannot be stored.
        await firstValueFrom(
          this.cardPhotos.upload(created.id, [row.photo]),
        ).catch(() => undefined);
        this.patch(row.id, { state: 'saved', include: false });
      } catch {
        this.patch(row.id, { state: 'error' });
      }
    }
    this.saving.set(false);
    this.store.dispatch(CardsActions.list());
    if (this.rows().every((r) => r.state === 'saved')) this.ref.close();
  }
}
