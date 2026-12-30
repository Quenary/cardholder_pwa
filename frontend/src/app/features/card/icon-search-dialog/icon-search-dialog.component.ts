import {
  ChangeDetectionStrategy,
  Component,
  computed,
  inject,
  signal,
} from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { FormControl, ReactiveFormsModule } from '@angular/forms';
import { MatButton, MatIconButton } from '@angular/material/button';
import { MatHint, MatSuffix } from '@angular/material/form-field';
import { MatIcon } from '@angular/material/icon';
import {
  MatDialogActions,
  MatDialogContent,
  MatDialogRef,
  MatDialogTitle,
} from '@angular/material/dialog';
import { MAT_DIALOG_DATA } from '@angular/material/dialog';
import { MatFormField, MatInput, MatLabel } from '@angular/material/input';
import { MatProgressSpinner } from '@angular/material/progress-spinner';
import { TranslatePipe } from '@ngx-translate/core';
import {
  catchError,
  debounceTime,
  distinctUntilChanged,
  finalize,
  from,
  map,
  of,
  startWith,
  switchMap,
} from 'rxjs';
import {
  brandIconColor,
  IBrandIcon,
  IconSearchService,
  logoChipBackground,
} from '../icon-search.service';
import {
  downloadWikimedia,
  IWikiLogo,
  searchWikimedia,
} from 'src/app/household/wikimedia';
import { HttpClient } from '@angular/common/http';
import { HouseholdSettingsService } from 'src/app/household/settings.service';

interface IBrandResult {
  name: string;
  domain: string;
  preview: string;
}

export interface IIconSearchDialogData {
  query: string;
  apiUrl: string;
  color: string | null;
}

export interface IIconSearchDialogResult {
  file?: File;
  brandDomain?: string;
}

@Component({
  selector: 'app-icon-search-dialog',
  imports: [
    ReactiveFormsModule,
    MatDialogTitle,
    MatDialogContent,
    MatDialogActions,
    MatButton,
    MatIconButton,
    MatIcon,
    MatFormField,
    MatLabel,
    MatHint,
    MatSuffix,
    MatInput,
    MatProgressSpinner,
    TranslatePipe,
  ],
  templateUrl: './icon-search-dialog.component.html',
  styleUrl: './icon-search-dialog.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class IconSearchDialogComponent {
  private readonly iconSearchService = inject(IconSearchService);
  private readonly dialogRef =
    inject<MatDialogRef<IconSearchDialogComponent, IIconSearchDialogResult>>(
      MatDialogRef,
    );
  private readonly data = inject<IIconSearchDialogData>(MAT_DIALOG_DATA);

  protected readonly queryControl = new FormControl(this.data.query ?? '', {
    nonNullable: true,
  });
  /** Empty means the glyph contrasts with the card color. */
  protected readonly glyphControl = new FormControl<string | null>(null);
  protected readonly glyphColor = toSignal(this.glyphControl.valueChanges, {
    initialValue: this.glyphControl.value,
  });
  protected readonly chipBackground = computed(() =>
    logoChipBackground(this.data.color),
  );
  /**
   * Glyph tint only. The SVG address stays fixed so a color change does not
   * ask the icon host for every tile again.
   */
  protected readonly icons = computed(() => {
    const glyph = this.glyphColor();
    return this.results().map((icon) => ({
      ...icon,
      glyph: brandIconColor(icon.prefix, this.data.color, glyph),
    }));
  });
  protected readonly results = signal<IBrandIcon[]>([]);
  protected readonly isLoading = signal(
    this.queryControl.value.trim().length > 0,
  );
  protected readonly error = signal(false);
  protected readonly picking = signal(false);
  protected readonly wikiLogos = signal<IWikiLogo[]>([]);
  protected readonly brands = signal<IBrandResult[]>([]);
  private readonly http = inject(HttpClient);
  private readonly engine = inject(HouseholdSettingsService).logoEngine;
  private readonly query = toSignal(this.queryControl.valueChanges, {
    initialValue: this.queryControl.value,
  });
  protected readonly showEmpty = computed(
    () =>
      !this.isLoading() &&
      !this.error() &&
      this.query().trim().length > 0 &&
      this.results().length === 0,
  );

  constructor() {
    this.queryControl.valueChanges
      .pipe(
        debounceTime(300),
        startWith(this.queryControl.value),
        map((query) => query.trim()),
        distinctUntilChanged(),
        switchMap((query) => {
          if (!query) {
            this.error.set(false);
            this.isLoading.set(false);
            return of<IBrandIcon[]>([]);
          }
          this.error.set(false);
          this.isLoading.set(true);
          return from(
            this.iconSearchService.search(this.data.apiUrl, query),
          ).pipe(
            catchError(() => {
              this.error.set(true);
              return of<IBrandIcon[]>([]);
            }),
            finalize(() => this.isLoading.set(false)),
          );
        }),
        takeUntilDestroyed(),
      )
      .subscribe((icons) => this.results.set(icons));

    this.queryControl.valueChanges
      .pipe(
        debounceTime(400),
        startWith(this.queryControl.value),
        map((query) => query.trim()),
        distinctUntilChanged(),
        switchMap((query) =>
          query && this.engine() === 'wikimedia'
            ? from(searchWikimedia(query)).pipe(
                catchError(() => of<IWikiLogo[]>([])),
              )
            : of<IWikiLogo[]>([]),
        ),
        takeUntilDestroyed(),
      )
      .subscribe((logos) => this.wikiLogos.set(logos));

    this.queryControl.valueChanges
      .pipe(
        debounceTime(400),
        startWith(this.queryControl.value),
        map((query) => query.trim()),
        distinctUntilChanged(),
        switchMap((query) =>
          query.length > 1 && this.engine() === 'logodev'
            ? this.http
                .get<IBrandResult[]>('/api/brands', { params: { q: query } })
                .pipe(catchError(() => of<IBrandResult[]>([])))
            : of<IBrandResult[]>([]),
        ),
        takeUntilDestroyed(),
      )
      .subscribe((brands) => this.brands.set(brands ?? []));
  }

  protected readonly linkError = signal(false);

  /** The server fetches the image, then it is uploaded like a chosen file. */
  protected onLink(url: string): void {
    if (!url.trim() || this.picking()) return;
    this.picking.set(true);
    this.linkError.set(false);
    this.http
      .post('/api/logos/from-url', { url }, { responseType: 'blob' })
      .subscribe({
        next: (blob) =>
          this.dialogRef.close({
            file: new File([blob], 'logo.webp', { type: 'image/webp' }),
          }),
        error: () => {
          this.linkError.set(true);
          this.picking.set(false);
        },
      });
  }

  protected onPickBrand(brand: IBrandResult): void {
    this.dialogRef.close({ brandDomain: brand.domain });
  }

  protected onPick(icon: IBrandIcon): void {
    if (this.picking()) {
      return;
    }
    this.picking.set(true);
    this.error.set(false);
    void this.iconSearchService
      .download(
        this.data.apiUrl,
        icon,
        this.data.color,
        this.glyphControl.value,
      )
      .then((file) => this.dialogRef.close({ file }))
      .catch(() => {
        this.error.set(true);
        this.picking.set(false);
      });
  }

  protected onPickWiki(logo: IWikiLogo): void {
    if (this.picking()) {
      return;
    }
    this.picking.set(true);
    void downloadWikimedia(logo)
      .then((file) => this.dialogRef.close({ file }))
      .catch(() => {
        this.error.set(true);
        this.picking.set(false);
      });
  }

  protected onClose(): void {
    this.dialogRef.close();
  }
}
