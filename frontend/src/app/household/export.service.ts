import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { SnackService } from '../core/services/snack.service';

@Injectable({ providedIn: 'root' })
export class ExportService {
  private readonly http = inject(HttpClient);
  private readonly snack = inject(SnackService);

  download(format: 'csv' | 'json'): void {
    // Fetched by HttpClient so that it carries the token.
    this.http
      .get('/api/export', { params: { format }, responseType: 'blob' })
      .subscribe({
        next: (blob) => {
          const link = document.createElement('a');
          link.href = URL.createObjectURL(blob);
          link.download = `carte-${new Date().toISOString().slice(0, 10)}.${format}`;
          document.body.appendChild(link);
          link.click();
          link.remove();
          setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
        },
        error: (error) => this.snack.error(error),
      });
  }
}
