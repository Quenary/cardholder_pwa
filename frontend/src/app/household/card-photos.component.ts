import {
  Component,
  DestroyRef,
  effect,
  inject,
  input,
  signal,
  untracked,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { MatDialog } from '@angular/material/dialog';
import { DomSanitizer, SafeUrl } from '@angular/platform-browser';
import { TranslatePipe } from '@ngx-translate/core';
import { CardPhotosService } from './card-photos.service';
import { openPhoto } from './photo-viewer.component';

interface IShot {
  /** Null until it is on the server. */
  id: number | null;
  url: string;
  src: SafeUrl;
}

/** Thumbnails of a card's photos: the ones kept, and the ones just taken. */
@Component({
  selector: 'app-card-photos',
  imports: [TranslatePipe],
  template: `
    @for (shot of shots(); track shot.url) {
      <button
        type="button"
        [attr.aria-label]="'HOUSEHOLD.PHOTO_ENLARGE' | translate"
        (click)="open(shot)">
        <img
          [src]="shot.src"
          alt="" />
      </button>
    }
  `,
  styles: `
    :host {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 8px;
      width: 100%;
    }
    button {
      width: 72px;
      height: 72px;
      padding: 0;
      overflow: hidden;
      border: 1px solid var(--mat-sys-outline-variant);
      border-radius: 10px;
      background: none;
      cursor: zoom-in;
    }
    img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }
  `,
})
export class CardPhotosComponent {
  private readonly photos = inject(CardPhotosService);
  private readonly matDialog = inject(MatDialog);
  private readonly sanitizer = inject(DomSanitizer);
  private readonly destroyRef = inject(DestroyRef);

  /** Null for a card not saved yet. */
  readonly cardId = input<number | null>(null);
  readonly caption = input('');

  protected readonly shots = signal<IShot[]>([]);
  private unsaved: Blob[] = [];
  /** Undefined until the first look, so that a new card starts clean too. */
  private shownFor: number | null | undefined;

  constructor() {
    effect(() => {
      const id = this.cardId();
      untracked(() => this.load(id));
    });
    this.destroyRef.onDestroy(() => this.clear());
  }

  /** Photos just taken: stored at once, or when the new card is saved. */
  add(blobs: Blob[]): void {
    this.shots.update((shots) => [
      ...shots,
      ...blobs.map((blob) => this.shot(null, blob)),
    ]);
    const id = this.cardId();
    if (id) {
      this.photos
        .upload(id, blobs)
        .pipe(takeUntilDestroyed(this.destroyRef))
        .subscribe(() => this.load(id, true));
    } else {
      this.unsaved = [...this.unsaved, ...blobs].slice(-4);
      this.photos.keepForNewCard(this.unsaved);
    }
  }

  protected open(shot: IShot): void {
    openPhoto(this.matDialog, {
      src: shot.src,
      caption: this.caption(),
      canDelete: shot.id !== null,
    })
      .afterClosed()
      .subscribe((result) => {
        if (result !== 'delete') return;
        this.photos.remove(shot.id).subscribe(() => {
          URL.revokeObjectURL(shot.url);
          this.shots.update((shots) => shots.filter((s) => s !== shot));
        });
      });
  }

  private load(cardId: number | null, again = false): void {
    if (!again && cardId === this.shownFor) return;
    this.shownFor = cardId;
    this.clear();
    // A photo taken for a card never saved must not end up on the next one.
    this.unsaved = [];
    this.photos.keepForNewCard([]);
    if (!cardId) return;
    this.photos
      .list(cardId)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (list) =>
          list.forEach(({ id }) =>
            this.photos
              .blob(id)
              .pipe(takeUntilDestroyed(this.destroyRef))
              .subscribe((blob) =>
                this.shots.update((shots) => [...shots, this.shot(id, blob)]),
              ),
          ),
        error: () => this.shots.set([]),
      });
  }

  private shot(id: number | null, blob: Blob): IShot {
    const url = URL.createObjectURL(blob);
    return { id, url, src: this.sanitizer.bypassSecurityTrustUrl(url) };
  }

  private clear(): void {
    this.shots().forEach((shot) => URL.revokeObjectURL(shot.url));
    this.shots.set([]);
  }
}
