import type { MatDialog } from '@angular/material/dialog';

/** Many cards at once, one photo each. Loaded only when asked for. */
export const openPhotoBulk = (dialog: MatDialog): void => {
  void import('./photo-bulk-dialog.component').then((c) =>
    dialog.open(c.PhotoBulkDialogComponent, {
      width: 'min(560px, calc(100% - 16px))',
      maxWidth: '100vw',
      disableClose: true,
    }),
  );
};
