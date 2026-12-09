import {
  ChangeDetectionStrategy,
  Component,
  effect,
  inject,
  signal,
  untracked,
} from '@angular/core';
import { MatButton } from '@angular/material/button';
import { MatIcon } from '@angular/material/icon';
import { Router, RouterLink } from '@angular/router';
import { TranslatePipe, TranslateService } from '@ngx-translate/core';
import { UserApiService } from 'src/app/entities/user/user-api.service';
import { IUserCreate, IUserUpdate } from 'src/app/entities/user/user-interface';
import { MatProgressSpinner } from '@angular/material/progress-spinner';
import { finalize } from 'rxjs';
import {
  FormGroup,
  FormControl,
  Validators,
  ReactiveFormsModule,
} from '@angular/forms';
import { ERegexp } from 'src/app/app.consts';
import { TInterfaceToForm } from 'src/app/shared/types/interface-to-form';
import { passwordMatchValidator } from 'src/app/shared/validators/passwords-match.validator';
import { PasswordsMatchErrorStateMatcher } from 'src/app/shared/validators/passwords-match.error-state-matcher';
import {
  MatInput,
  MatFormField,
  MatLabel,
  MatSuffix,
  MatError,
} from '@angular/material/input';
import { MatHint } from '@angular/material/form-field';
import { SnackService } from 'src/app/core/services/snack.service';
import { Store } from '@ngrx/store';
import { selectAppOwnerSetupRequired } from 'src/app/state/app.selectors';

@Component({
  selector: 'app-register',
  imports: [
    MatIcon,
    MatButton,
    TranslatePipe,
    MatProgressSpinner,
    RouterLink,
    MatInput,
    MatIcon,
    MatFormField,
    MatLabel,
    ReactiveFormsModule,
    MatSuffix,
    MatError,
    MatHint,
  ],
  templateUrl: './register.component.html',
  styleUrl: './register.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class RegisterComponent {
  protected readonly passwordsMatchErrorStateMatcher =
    new PasswordsMatchErrorStateMatcher();
  private readonly userApiService = inject(UserApiService);
  private readonly router = inject(Router);
  private readonly translateService = inject(TranslateService);
  private readonly snackService = inject(SnackService);
  private readonly store = inject(Store);

  protected readonly isLoading = signal(false);
  protected readonly ownerSetupRequired = this.store.selectSignal(
    selectAppOwnerSetupRequired,
  );
  protected readonly hidePassword = signal(true);
  protected readonly hideConfirmPassword = signal(true);
  protected readonly form = new FormGroup<
    TInterfaceToForm<IUserCreate & IUserUpdate>
  >(
    {
      username: new FormControl<string>(null, [
        Validators.required,
        Validators.pattern(ERegexp.login),
      ]),
      password: new FormControl<string>(null, [
        Validators.required,
        Validators.pattern(ERegexp.password),
      ]),
      confirm_password: new FormControl<string>(null, [
        Validators.required,
        Validators.pattern(ERegexp.password),
      ]),
      email: new FormControl<string>(null, [
        Validators.required,
        Validators.email,
      ]),
      setup_token: new FormControl<string>(null),
    },
    [passwordMatchValidator()],
  );
  private readonly _ownerSetupValidators = effect(() => {
    const required = this.ownerSetupRequired();
    const control = this.form.controls.setup_token;
    untracked(() => {
      // null means the public settings have not arrived. Keep the token
      // required so the form cannot claim the owner without it.
      if (required !== false) {
        control.setValidators(Validators.required);
      } else {
        control.clearValidators();
        control.setValue(null);
      }
      control.updateValueAndValidity();
    });
  });

  protected onSubmit(): void {
    if (this.form.invalid) {
      return;
    }

    this.isLoading.set(true);
    this.userApiService
      .create(this.form.getRawValue())
      .pipe(
        finalize(() => {
          this.isLoading.set(false);
        }),
      )
      .subscribe({
        next: () => {
          this.snackService.success(
            this.translateService.instant('REGISTER.SUCCESS'),
          );
          this.router.navigate(['/auth']);
        },
        error: (error) => {
          this.snackService.error(error);
        },
      });
  }
}
