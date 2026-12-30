import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Actions, ofType } from '@ngrx/effects';
import { Observable } from 'rxjs';
import { CardsActions } from '../entities/cards/state/cards.actions';

export interface ICardPhoto {
  id: number;
  created_at: string;
  expires_at: string | null;
}

export interface IPhotoKeep {
  /** Days a photo is kept: 0 never, -1 forever. */
  days: number;
  count: number;
}

const BASE = '/api/card-photos';
/** The service worker would otherwise keep a copy on the phone for months. */
const headers = { 'ngsw-bypass': 'true' };

/** The photos cards were made from, kept on the server for a while. */
@Injectable({ providedIn: 'root' })
export class CardPhotosService {
  private readonly httpClient = inject(HttpClient);
  /** Photos of a card that does not exist yet: sent once it is saved. */
  private pending: Blob[] = [];
  constructor() {
    inject(Actions)
      .pipe(ofType(CardsActions.createSuccess))
      .subscribe(({ info }) => {
        const photos = this.pending;
        this.pending = [];
        if (photos.length) this.upload(info.id, photos).subscribe();
      });
  }

  keepForNewCard(photos: Blob[]): void {
    this.pending = photos;
  }

  upload(cardId: number, photos: Blob[]): Observable<unknown> {
    const body = new FormData();
    photos
      .slice(0, 4)
      .forEach((photo, i) => body.append('files', photo, `photo-${i}.jpg`));
    return this.httpClient.post(`${BASE}/card/${cardId}`, body, { headers });
  }

  list(cardId: number): Observable<ICardPhoto[]> {
    return this.httpClient.get<ICardPhoto[]>(`${BASE}/card/${cardId}`, {
      headers,
    });
  }

  blob(photoId: number): Observable<Blob> {
    return this.httpClient.get(`${BASE}/${photoId}`, {
      headers,
      responseType: 'blob',
    });
  }

  remove(photoId: number): Observable<unknown> {
    return this.httpClient.delete(`${BASE}/${photoId}`, { headers });
  }

  settings(): Observable<IPhotoKeep> {
    return this.httpClient.get<IPhotoKeep>(`${BASE}/settings`, { headers });
  }

  setKeep(days: number): Observable<IPhotoKeep> {
    return this.httpClient.put<IPhotoKeep>(
      `${BASE}/settings`,
      { days },
      { headers },
    );
  }

  removeAll(): Observable<IPhotoKeep> {
    return this.httpClient.delete<IPhotoKeep>(BASE, { headers });
  }
}
