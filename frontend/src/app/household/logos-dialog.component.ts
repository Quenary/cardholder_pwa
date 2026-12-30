import { AsyncPipe } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Component, DestroyRef, inject, signal } from '@angular/core';
import { DomSanitizer, SafeUrl } from '@angular/platform-browser';
import { MatButton, MatIconButton } from '@angular/material/button';
import {
  MatDialog,
  MatDialogActions,
  MatDialogClose,
  MatDialogContent,
  MatDialogTitle,
} from '@angular/material/dialog';
import { MatIcon } from '@angular/material/icon';
import { Store } from '@ngrx/store';
import { TranslatePipe } from '@ngx-translate/core';
import { Observable } from 'rxjs';
import { SnackService } from '../core/services/snack.service';
import { CardApiService } from '../entities/cards/cards-api.service';
import { ICard } from '../entities/cards/cards-interface';
import { CardsActions } from '../entities/cards/state/cards.actions';
import {
  IconSearchDialogComponent,
  IIconSearchDialogData,
  IIconSearchDialogResult,
} from '../features/card/icon-search-dialog/icon-search-dialog.component';
import { CardLogoPipe } from '../shared/pipes/card-logo.pipe';
import { selectAppIconSearchApiUrl } from '../state/app.selectors';

interface IShop {
  id: number;
  name: string;
  color: string | null;
  version: string;
}

/** Look a logo up again, or replace it: it applies to the whole shop. */
@Component({
  selector: 'app-logos-dialog',
  imports: [
    AsyncPipe,
    CardLogoPipe,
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
    <h2 mat-dialog-title>{{ 'HOUSEHOLD.LOGOS' | translate }}</h2>
    <mat-dialog-content>
      <p>{{ 'HOUSEHOLD.LOGOS_HINT' | translate }}</p>
      @for (card of cards(); track card.id) {
        <div class="row">
          <div class="thumb">
            @if (card | cardLogo | async; as logo) {
              <img
                [src]="logo"
                alt="" />
            }
          </div>
          <span>{{ card.name }}</span>
          <button
            mat-icon-button
            type="button"
            [disabled]="busy()"
            [attr.aria-label]="'HOUSEHOLD.RELOAD_ONE' | translate"
            (click)="reload(card)">
            <mat-icon>refresh</mat-icon>
          </button>
          <button
            mat-icon-button
            type="button"
            [disabled]="busy()"
            [attr.aria-label]="'HOUSEHOLD.SEARCH_LOGO' | translate"
            (click)="search(card)">
            <mat-icon>image_search</mat-icon>
          </button>
          <button
            mat-icon-button
            type="button"
            [disabled]="busy()"
            [attr.aria-label]="'HOUSEHOLD.UPLOAD_LOGO' | translate"
            (click)="file.click()">
            <mat-icon>upload</mat-icon>
          </button>
          <input
            #file
            type="file"
            accept="image/*"
            hidden
            (change)="upload(card, file)" />
        </div>
      }
      <h3>{{ 'HOUSEHOLD.SHOPS' | translate }}</h3>
      @for (shop of shops(); track shop.id) {
        <div class="row">
          <div class="thumb">
            @if (images()[shop.version]; as logo) {
              <img
                [src]="logo"
                alt="" />
            }
          </div>
          <span>{{ shop.name }}</span>
          <button
            mat-icon-button
            type="button"
            [disabled]="busy()"
            [attr.aria-label]="'HOUSEHOLD.RELOAD_ONE' | translate"
            (click)="resetShop(shop)">
            <mat-icon>refresh</mat-icon>
          </button>
          <button
            mat-icon-button
            type="button"
            [disabled]="busy()"
            [attr.aria-label]="'HOUSEHOLD.SEARCH_LOGO' | translate"
            (click)="searchShop(shop)">
            <mat-icon>image_search</mat-icon>
          </button>
          <button
            mat-icon-button
            type="button"
            [disabled]="busy()"
            [attr.aria-label]="'HOUSEHOLD.UPLOAD_LOGO' | translate"
            (click)="shopFile.click()">
            <mat-icon>upload</mat-icon>
          </button>
          <input
            #shopFile
            type="file"
            accept="image/*"
            hidden
            (change)="uploadShop(shop, shopFile)" />
        </div>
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
    .row {
      display: flex;
      align-items: center;
      gap: 4px;
      padding: 4px 0;

      span {
        flex: 1;
        min-width: 0;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
    }
    .thumb {
      display: flex;
      flex: none;
      align-items: center;
      justify-content: center;
      width: 40px;
      height: 40px;
      margin-right: 8px;
      border-radius: 8px;
      background: #fff;

      img {
        max-width: 100%;
        max-height: 100%;
        border-radius: 6px;
      }
    }
  `,
})
export class LogosDialogComponent {
  private readonly api = inject(CardApiService);
  private readonly http = inject(HttpClient);
  private readonly dialog = inject(MatDialog);
  private readonly snack = inject(SnackService);
  private readonly store = inject(Store);
  private readonly apiUrl = this.store.selectSignal(selectAppIconSearchApiUrl);

  protected readonly cards = signal<ICard[]>([]);
  protected readonly busy = signal(false);

  protected readonly shops = signal<IShop[]>([]);
  /** Object URLs of the shop logos, by version (the endpoint needs the token). */
  protected readonly images = signal<Record<string, SafeUrl>>({});
  private readonly sanitizer = inject(DomSanitizer);
  private readonly urls: string[] = [];

  constructor() {
    inject(DestroyRef).onDestroy(() =>
      this.urls.forEach((url) => URL.revokeObjectURL(url)),
    );
    this.load();
  }

  private loadShops(): void {
    this.http.get<IShop[]>('/api/shops').subscribe({
      next: (shops) => {
        this.shops.set(shops);
        shops
          .filter((shop) => !this.images()[shop.version])
          .forEach((shop) => this.loadImage(shop));
      },
      error: (error) => this.snack.error(error),
    });
  }

  private loadImage(shop: IShop): void {
    this.http
      .get(`/api/shops/${shop.id}/logo`, {
        responseType: 'blob',
        params: { v: shop.version },
      })
      .subscribe((blob) => {
        const url = URL.createObjectURL(blob);
        this.urls.push(url);
        this.images.update((all) => ({
          ...all,
          [shop.version]: this.sanitizer.bypassSecurityTrustUrl(url),
        }));
      });
  }

  protected resetShop(shop: IShop): void {
    this.run(this.http.post(`/api/shops/${shop.id}/reset`, {}));
  }

  protected uploadShop(shop: IShop, input: HTMLInputElement): void {
    const file = input.files?.[0];
    input.value = '';
    if (file) this.sendShopFile(shop, file);
  }

  private sendShopFile(shop: IShop, file: File): void {
    const form = new FormData();
    // iOS can hand over a file without a name, which the server rejects.
    form.append('file', file, file.name || 'logo');
    this.run(this.http.post(`/api/shops/${shop.id}/logo`, form));
  }

  protected searchShop(shop: IShop): void {
    this.pickLogo(shop.name, shop.color).subscribe((result) => {
      if (result?.brandDomain) {
        this.run(
          this.http.post(`/api/shops/${shop.id}/brand`, {
            domain: result.brandDomain,
          }),
        );
      } else if (result?.file) {
        this.sendShopFile(shop, result.file);
      }
    });
  }

  private load(): void {
    this.loadShops();
    this.http.get<ICard[]>('/api/cards').subscribe({
      next: (cards) =>
        this.cards.set([...cards].sort((a, b) => a.name.localeCompare(b.name))),
      error: (error) => this.snack.error(error),
    });
  }

  private run(request: Observable<unknown>): void {
    this.busy.set(true);
    request.subscribe({
      next: () => {
        this.busy.set(false);
        this.load();
        this.store.dispatch(CardsActions.list());
      },
      error: (error) => {
        this.busy.set(false);
        this.snack.error(error);
      },
    });
  }

  protected reload(card: ICard): void {
    this.run(this.api.reloadBrand(card.id));
  }

  protected upload(card: ICard, input: HTMLInputElement): void {
    const file = input.files?.[0];
    input.value = '';
    if (file) this.run(this.api.uploadLogo(card.id, file));
  }

  private pickLogo(query: string, color: string | null) {
    return this.dialog
      .open<
        IconSearchDialogComponent,
        IIconSearchDialogData,
        IIconSearchDialogResult
      >(IconSearchDialogComponent, {
        width: 'min(480px, calc(100% - 32px))',
        data: { query, apiUrl: this.apiUrl(), color },
      })
      .afterClosed();
  }

  protected search(card: ICard): void {
    this.pickLogo(card.name, card.color).subscribe((result) => {
      if (result?.brandDomain) {
        this.run(this.api.setBrand(card.id, result.brandDomain));
      } else if (result?.file) {
        this.run(this.api.uploadLogo(card.id, result.file));
      }
    });
  }
}
