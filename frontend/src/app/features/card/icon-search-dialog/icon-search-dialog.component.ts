import {
  ChangeDetectionStrategy,
  Component,
  computed,
  inject,
  signal,
} from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { FormControl, ReactiveFormsModule } from '@angular/forms';
import { MatButton } from '@angular/material/button';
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
import { IBrandIcon, IconSearchService } from '../icon-search.service';

export interface IIconSearchDialogData {
  query: string;
  apiUrl: string;
  color: string | null;
}

export interface IIconSearchDialogResult {
  file: File;
}

@Component({
  selector: 'app-icon-search-dialog',
  imports: [
    ReactiveFormsModule,
    MatDialogTitle,
    MatDialogContent,
    MatDialogActions,
    MatButton,
    MatFormField,
    MatLabel,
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
  protected readonly results = signal<IBrandIcon[]>([]);
  protected readonly isLoading = signal(
    this.queryControl.value.trim().length > 0,
  );
  protected readonly error = signal(false);
  protected readonly picking = signal(false);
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
            this.iconSearchService.search(
              this.data.apiUrl,
              query,
              this.data.color,
            ),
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
  }

  protected onPick(icon: IBrandIcon): void {
    if (this.picking()) {
      return;
    }
    this.picking.set(true);
    this.error.set(false);
    void this.iconSearchService
      .download(this.data.apiUrl, icon, this.data.color)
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
