import { Component, inject } from '@angular/core';
import { MatButton } from '@angular/material/button';
import {
  MatDialogActions,
  MatDialogClose,
  MatDialogContent,
  MatDialogTitle,
} from '@angular/material/dialog';
import { TranslatePipe } from '@ngx-translate/core';
import { NearbyService } from './nearby.service';

/** The permission was refused: only the person can turn it back on. */
@Component({
  selector: 'app-location-dialog',
  imports: [
    MatButton,
    MatDialogTitle,
    MatDialogContent,
    MatDialogActions,
    MatDialogClose,
    TranslatePipe,
  ],
  template: `
    <h2 mat-dialog-title>{{ 'HOUSEHOLD.LOCATION_TITLE' | translate }}</h2>
    <mat-dialog-content>
      <p>{{ 'HOUSEHOLD.LOCATION_WHY' | translate }}</p>
      <p>
        <strong>iPhone</strong>:
        {{ 'HOUSEHOLD.LOCATION_IOS' | translate }}
      </p>
      <p>
        <strong>Android</strong>:
        {{ 'HOUSEHOLD.LOCATION_ANDROID' | translate }}
      </p>
    </mat-dialog-content>
    <mat-dialog-actions align="end">
      <button
        mat-button
        mat-dialog-close>
        {{ 'GENERAL.CLOSE' | translate }}
      </button>
      <button
        mat-flat-button
        mat-dialog-close
        (click)="retry()">
        {{ 'HOUSEHOLD.RETRY' | translate }}
      </button>
    </mat-dialog-actions>
  `,
})
export class LocationDialogComponent {
  private readonly nearby = inject(NearbyService);

  protected retry(): void {
    this.nearby.refresh(true);
  }
}
