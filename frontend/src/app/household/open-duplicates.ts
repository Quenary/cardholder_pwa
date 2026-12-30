import { MatDialog } from '@angular/material/dialog';

export const openDuplicates = (dialog: MatDialog): void => {
  void import('./duplicates-dialog.component').then((c) =>
    dialog.open(c.DuplicatesDialogComponent, {
      width: 'min(640px, calc(100% - 16px))',
      maxWidth: '100vw',
    }),
  );
};
