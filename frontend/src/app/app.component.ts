import { HouseholdSettingsService } from './household/settings.service';
import { Component, computed, effect, inject, signal } from '@angular/core';
import { HolderMenuComponent } from './household/holder-menu.component';
import { HoldersService } from './household/holders.service';
import { NearbyService } from './household/nearby.service';
import { LocationDialogComponent } from './household/location-dialog.component';
import { MatDialog } from '@angular/material/dialog';
import { HouseholdSessionService } from './household/session.service';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { MatBadge } from '@angular/material/badge';
import {
  MatSidenavContainer,
  MatSidenav,
  MatSidenavContent,
} from '@angular/material/sidenav';
import { TranslatePipe, TranslateService } from '@ngx-translate/core';
import { MatIconButton } from '@angular/material/button';
import { MatIcon } from '@angular/material/icon';
import { MatToolbar } from '@angular/material/toolbar';
import {
  MatNavList,
  MatListItem,
  MatListItemIcon,
} from '@angular/material/list';
import { Store } from '@ngrx/store';
import { selectAuthIsAuthorized } from './entities/auth/state/auth.selectors';
import { AuthActions } from './entities/auth/state/auth.actions';
import { selectAppIsOffline } from './state/app.selectors';
import { MatProgressSpinner } from '@angular/material/progress-spinner';
import { selectUserIsAdmin } from './entities/user/state/user.selectors';
import { toSignal } from '@angular/core/rxjs-interop';
import { PendingSharesService } from './features/shared-cards/services/pending-shares.service';

interface INavItem {
  name: string;
  icon: string;
  link?: string;
  badge?: number;
  onClick?: () => unknown;
}

@Component({
  selector: 'app-root',
  imports: [
    RouterOutlet,
    MatSidenavContainer,
    MatSidenav,
    MatSidenavContent,
    TranslatePipe,
    RouterLink,
    MatIcon,
    MatToolbar,
    MatListItem,
    MatNavList,
    MatListItemIcon,
    RouterLinkActive,
    MatIconButton,
    MatProgressSpinner,
    MatBadge,
    HolderMenuComponent,
  ],
  host: { '(document:visibilitychange)': 'onVisible()' },
  templateUrl: './app.component.html',
  styleUrl: './app.component.scss',
})
export class AppComponent {
  private readonly store = inject(Store);
  private readonly translateService = inject(TranslateService);
  private readonly pendingShares = inject(PendingSharesService);

  protected readonly isOffline = this.store.selectSignal(selectAppIsOffline);

  protected readonly links = computed<INavItem[]>(() => {
    const isAdmin = this.isAdmin();
    const navTranslations = this.navTranslations();
    const pending = this.pendingShares.count();
    return [
      {
        name: navTranslations.CARD,
        icon: 'credit_card_outlined',
        link: '/cards',
      },
      {
        name: navTranslations.SHARED_CARDS,
        icon: 'group',
        link: '/cards/shared',
        badge: pending,
      },
      {
        name: navTranslations.USER,
        icon: 'person_outlined',
        link: '/user',
      },
      ...(isAdmin
        ? [
            {
              name: navTranslations.ADMIN,
              icon: 'admin_panel_settings',
              link: '/admin',
            },
          ]
        : []),
      {
        name: navTranslations.ABOUT,
        icon: 'info_outlined',
        link: '/about',
      },
      {
        name: navTranslations.EXIT,
        icon: 'logout',
        onClick: () => {
          this.store.dispatch(AuthActions.logout());
        },
      },
    ];
  });
  /**
   * Whether to show authorized content (navigation, header, e.g.)
   */
  protected readonly isAuthorized = this.store.selectSignal(
    selectAuthIsAuthorized,
  );
  /**
   * Side nav opened flag
   */
  protected readonly sidenavOpened = signal(false);

  private readonly household = inject(HouseholdSessionService);
  private readonly holders = inject(HoldersService);
  private readonly nearby = inject(NearbyService);

  private readonly dialog = inject(MatDialog);
  private locationAsked = false;
  /** Created at start, so the chosen theme applies right away. */
  protected readonly householdSettings = inject(HouseholdSettingsService);

  constructor() {
    // Once per start of the app, when the position has been refused.
    effect(() => {
      if (this.nearby.state() === 'denied' && !this.locationAsked) {
        this.locationAsked = true;
        this.dialog.open(LocationDialogComponent, {
          width: 'min(440px, calc(100% - 32px))',
        });
      }
    });
    effect(() => {
      if (this.isAuthorized()) {
        this.holders.load();
        this.nearby.refresh();
      }
    });
    void this.household.renewAccessIfExpired();
  }

  /** Behind Cloudflare Access there is one shared account and no menu. */
  protected isHousehold(): boolean {
    return this.household.isHousehold();
  }

  protected onVisible(): void {
    if (document.visibilityState === 'visible' && this.isAuthorized()) {
      void this.household.renewAccessIfExpired();
      this.holders.load();
      this.nearby.refresh();
    }
  }

  private readonly isAdmin = this.store.selectSignal(selectUserIsAdmin);
  private readonly navTranslations = toSignal(
    this.translateService.getStreamOnTranslationChange('NAV'),
    { initialValue: {} as object },
  );
}
