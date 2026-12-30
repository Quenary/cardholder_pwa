import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Store } from '@ngrx/store';
import { catchError, map, Observable, of, tap } from 'rxjs';
import { ITokenResponse } from '../entities/auth/auth-interface';
import { AuthActions } from '../entities/auth/state/auth.actions';
import { UserActions } from '../entities/user/state/user.actions';

const KEY = 'household';

/**
 * Sign in without a password when the app sits behind Cloudflare Access.
 * The server checks the Access identity and answers with ordinary app tokens.
 */
@Injectable({ providedIn: 'root' })
export class HouseholdSessionService {
  private readonly http = inject(HttpClient);
  private readonly store = inject(Store);

  /** True once this device has signed in through Access. */
  isHousehold(): boolean {
    return localStorage.getItem(KEY) === '1';
  }

  signIn(): Observable<boolean> {
    // The url contains '/token', so the auth interceptor leaves it alone.
    return this.http.post<ITokenResponse>('/api/token/cf', {}).pipe(
      tap((tokenResponse) => {
        localStorage.setItem(KEY, '1');
        this.store.dispatch(AuthActions.tokensReplaced({ tokenResponse }));
        this.store.dispatch(UserActions.read());
      }),
      map(() => true),
      catchError(() => of(false)),
    );
  }

  /**
   * The Access session expires on its own, after which every api call is
   * redirected to the Google sign in. Only a full page load can follow that.
   */
  async renewAccessIfExpired(): Promise<void> {
    if (!this.isHousehold() || !navigator.onLine) return;
    try {
      const response = await fetch('/api/public/health?ngsw-bypass=1', {
        redirect: 'manual',
        cache: 'no-store',
      });
      if (response.type === 'opaqueredirect') {
        // ngsw-bypass makes the service worker let the navigation through.
        location.assign('/?ngsw-bypass=1');
      }
    } catch {
      // Offline or server down: keep showing the cached cards.
    }
  }
}
