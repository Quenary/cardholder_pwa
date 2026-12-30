import { Injectable } from '@angular/core';

/** A photo taken on the home screen, to be read by the new card screen. */
@Injectable({ providedIn: 'root' })
export class CameraHandoverService {
  private taken: File[] = [];

  handOver(files: File[]): void {
    this.taken = files;
  }

  takeOver(): File[] {
    const files = this.taken;
    this.taken = [];
    return files;
  }
}
