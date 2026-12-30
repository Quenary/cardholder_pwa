import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { Store } from '@ngrx/store';
import { first, of, switchMap, tap } from 'rxjs';
import { selectAuthTokenResponse } from 'src/app/entities/auth/state/auth.selectors';
import { HouseholdSessionService } from 'src/app/household/session.service';

export const authGuard: CanActivateFn = () => {
  const store = inject(Store);
  const router = inject(Router);
  const household = inject(HouseholdSessionService);
  return store.select(selectAuthTokenResponse).pipe(
    first(),
    switchMap((tokenResponse) =>
      tokenResponse ? of(true) : household.signIn(),
    ),
    tap((res) => {
      if (!res) {
        router.navigate(['/auth']);
      }
    }),
  );
};
