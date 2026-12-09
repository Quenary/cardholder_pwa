import { ComponentFixture, TestBed } from '@angular/core/testing';
import { RegisterComponent } from './register.component';
import { provideRouter } from '@angular/router';
import { UserApiService } from 'src/app/entities/user/user-api.service';
import { Mocked } from 'vitest';
import { provideTranslateService } from '@ngx-translate/core';
import { of } from 'rxjs';
import { Component } from '@angular/core';
import { MockStore, provideMockStore } from '@ngrx/store/testing';
import { ITestAppState, testAppState } from 'src/testing';
import { EPublicSettingKey } from 'src/app/entities/public/public-interface';

@Component({})
class DummyComponent {}

describe('RegisterComponent', () => {
  let component: RegisterComponent;
  let fixture: ComponentFixture<RegisterComponent>;

  let userApiServiceMock: Partial<Mocked<UserApiService>>;

  beforeEach(async () => {
    userApiServiceMock = {
      create: vi.fn().mockReturnValue(of({})),
    };

    await TestBed.configureTestingModule({
      imports: [RegisterComponent],
      providers: [
        provideRouter([
          {
            path: 'auth',
            component: DummyComponent,
          },
        ]),
        provideTranslateService(),
        provideMockStore({ initialState: testAppState }),
        {
          provide: UserApiService,
          useValue: userApiServiceMock,
        },
      ],
    }).compileComponents();
  });

  it('should create', () => {
    fixture = TestBed.createComponent(RegisterComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
    expect(component).toBeTruthy();
  });

  function render(ownerSetup: boolean | 'missing'): RegisterComponent {
    const settings =
      ownerSetup === 'missing'
        ? []
        : [{ key: EPublicSettingKey.OWNER_SETUP_REQUIRED, value: ownerSetup }];
    const state: ITestAppState = {
      ...testAppState,
      app: { ...testAppState.app, settings },
    };
    TestBed.inject(MockStore).setState(state);
    fixture = TestBed.createComponent(RegisterComponent);
    fixture.detectChanges();
    return fixture.componentInstance;
  }

  describe('onSubmit', () => {
    it('calls create when valid', () => {
      component = render(false);

      component['form'].patchValue({
        username: 'user1',
        email: 'testemail@google.com',
        password: '123456Qq',
        confirm_password: '123456Qq',
      });
      fixture.detectChanges();

      component['onSubmit']();

      expect(userApiServiceMock.create).toHaveBeenCalledTimes(1);
      expect(fixture.nativeElement.querySelector('#setup_token')).toBeNull();
      expect(userApiServiceMock.create).toHaveBeenCalledWith(
        expect.objectContaining({ setup_token: null }),
      );
    });

    it('does not call create when invalid', () => {
      component = render(false);

      component['form'].patchValue({});
      component['onSubmit']();

      component['form'].patchValue({
        username: 'user1',
        email: 'testemail@google.com',
        password: '123456Qq',
        confirm_password: '1234',
      });
      component['onSubmit']();

      component['form'].patchValue({
        username: '1',
        email: 'testemail@google.com',
        password: '123456Qq',
        confirm_password: '123456Qq',
      });
      component['onSubmit']();

      component['form'].patchValue({
        username: 'user1',
        email: 'invalidemail',
        password: '123456Qq',
        confirm_password: '123456Qq',
      });
      component['onSubmit']();

      expect(userApiServiceMock.create).toHaveBeenCalledTimes(0);
    });
  });

  describe('owner setup', () => {
    it('shows the token field and blocks submit without it', () => {
      const component = render(true);

      expect(fixture.nativeElement.querySelector('#setup_token')).toBeTruthy();
      component['form'].patchValue({
        username: 'user1',
        email: 'testemail@google.com',
        password: '123456Qq',
        confirm_password: '123456Qq',
      });
      component['onSubmit']();

      expect(userApiServiceMock.create).not.toHaveBeenCalled();
    });

    it('keeps the token required until settings arrive', () => {
      const component = render('missing');

      expect(fixture.nativeElement.querySelector('#setup_token')).toBeTruthy();
      component['form'].patchValue({
        username: 'user1',
        email: 'testemail@google.com',
        password: '123456Qq',
        confirm_password: '123456Qq',
      });
      component['onSubmit']();

      expect(userApiServiceMock.create).not.toHaveBeenCalled();
    });

    it('sends the token', () => {
      const component = render(true);

      component['form'].patchValue({
        username: 'user1',
        email: 'testemail@google.com',
        password: '123456Qq',
        confirm_password: '123456Qq',
        setup_token: 'setup-token',
      });
      component['onSubmit']();

      expect(userApiServiceMock.create).toHaveBeenCalledWith(
        expect.objectContaining({ setup_token: 'setup-token' }),
      );
    });
  });
});
