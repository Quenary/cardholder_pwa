import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Store } from '@ngrx/store';
import { TranslateService } from '@ngx-translate/core';
import { SnackService } from '../core/services/snack.service';
import { CardsActions } from '../entities/cards/state/cards.actions';
import { HoldersService } from './holders.service';

interface IImportResult {
  added: number;
  skipped: number;
  invalid: number;
}

/** Bulk import of a Catima or own backup file. */
@Injectable({ providedIn: 'root' })
export class ImportService {
  private readonly http = inject(HttpClient);
  private readonly snack = inject(SnackService);
  private readonly store = inject(Store);
  private readonly translate = inject(TranslateService);
  private readonly holders = inject(HoldersService);

  upload(input: HTMLInputElement): void {
    const file = input.files?.[0];
    input.value = '';
    if (!file) return;
    this.send(file);
  }

  private send(file: File, password?: string): void {
    const form = new FormData();
    form.append('file', file, file.name || 'cards');
    if (password) form.append('password', password);
    this.http.post<IImportResult>('/api/import', form).subscribe({
      next: (result) => {
        this.snack.success(
          this.translate.instant('HOUSEHOLD.IMPORTED', result),
        );
        this.holders.load();
        this.store.dispatch(CardsActions.list());
        // Logos arrive a little later, fetched by the server.
        setTimeout(() => this.store.dispatch(CardsActions.list()), 8000);
      },
      error: (error: HttpErrorResponse) => {
        if (error.status !== 423) return this.snack.error(error);
        // Stocard and Klarna send a protected zip with its password.
        const typed = window.prompt(
          this.translate.instant('HOUSEHOLD.ZIP_PASSWORD'),
        );
        if (typed) this.send(file, typed);
      },
    });
  }
}
