import { ComponentFixture, TestBed } from '@angular/core/testing';
import { CardComponent } from './card.component';
import { provideRouter } from '@angular/router';
import { ITestAppState, testAppState } from 'src/testing';
import { MockStore, provideMockStore } from '@ngrx/store/testing';
import { CardsActions } from 'src/app/entities/cards/state/cards.actions';
import { provideTranslateService } from '@ngx-translate/core';
import { provideMockActions } from '@ngrx/effects/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { MatDialog } from '@angular/material/dialog';
import { Action } from '@ngrx/store';
import { of, Subject } from 'rxjs';
import { ICard } from 'src/app/entities/cards/cards-interface';
import { EPublicSettingKey } from 'src/app/entities/public/public-interface';
import { IconSearchDialogComponent } from './icon-search-dialog/icon-search-dialog.component';

describe('CardComponent', () => {
  let fixture: ComponentFixture<CardComponent>;
  let component: CardComponent;

  let storeMock: MockStore;
  let initialState: ITestAppState;
  let actions$: Subject<Action>;
  let dialogOpen: ReturnType<typeof vi.fn>;

  beforeEach(async () => {
    initialState = { ...testAppState };
    actions$ = new Subject<Action>();
    dialogOpen = vi.fn();

    await TestBed.configureTestingModule({
      providers: [
        provideMockStore({ initialState }),
        provideRouter([]),
        provideTranslateService(),
        provideMockActions(() => actions$),
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: MatDialog, useValue: { open: dialogOpen } },
      ],
      imports: [CardComponent],
    }).compileComponents();

    storeMock = TestBed.inject(MockStore);
  });

  it('should create', () => {
    fixture = TestBed.createComponent(CardComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
    expect(component).toBeTruthy();
  });

  describe('onSubmit', () => {
    it('dispatches save for a valid form', () => {
      fixture = TestBed.createComponent(CardComponent);
      component = fixture.componentInstance;
      const dispatchSpy = vi.spyOn(storeMock, 'dispatch');
      fixture.detectChanges();

      component['form'].patchValue({
        code: '12345678',
        code_type: 'ean8',
        name: 'newcard',
      });
      component['onSubmit']();

      expect(dispatchSpy).toHaveBeenCalledWith(CardsActions.saveCard());
    });

    it('does not dispatch for an invalid form', () => {
      fixture = TestBed.createComponent(CardComponent);
      component = fixture.componentInstance;
      const dispatchSpy = vi.spyOn(storeMock, 'dispatch');
      fixture.detectChanges();

      component['form'].patchValue({
        code: '12345678',
        code_type: null,
        name: 'newcard',
      });
      component['onSubmit']();

      component['form'].patchValue({
        code: null,
        code_type: 'ean8',
        name: 'newcard',
      });
      component['onSubmit']();

      component['form'].patchValue({
        code: '12345678',
        code_type: 'ean8',
        name: null,
      });
      component['onSubmit']();

      expect(dispatchSpy).not.toHaveBeenCalledWith(
        expect.objectContaining({ type: CardsActions.update.type }),
      );
    });
  });

  describe('icon search', () => {
    const render = (iconUrl: string | null, saved: boolean) => {
      const info = initialState.cards.list[0];
      storeMock.setState({
        ...initialState,
        app: {
          ...initialState.app,
          settings:
            iconUrl === null
              ? []
              : [
                  {
                    key: EPublicSettingKey.ICON_SEARCH_API_URL,
                    value: iconUrl,
                  },
                ],
        },
        cards: {
          ...initialState.cards,
          active: saved
            ? {
                info: { ...info, has_logo: false } as ICard,
                form: {
                  code: info.code,
                  code_type: info.code_type,
                  name: info.name,
                  description: info.description,
                  color: info.color,
                },
                hasChanges: false,
              }
            : null,
        },
      });
      fixture = TestBed.createComponent(CardComponent);
      component = fixture.componentInstance;
      fixture.detectChanges();
    };

    it('hides the button when the search url is empty', () => {
      render('', true);

      expect(
        fixture.nativeElement.querySelector('#card-logo-icon-search'),
      ).toBeNull();
    });

    it('shows the button when the setting is missing', () => {
      render(null, true);

      expect(
        fixture.nativeElement.querySelector('#card-logo-icon-search'),
      ).toBeTruthy();
    });

    it('uploads the chosen svg', () => {
      const file = new File(['<svg></svg>'], 'simple-icons-lidl.svg', {
        type: 'image/svg+xml',
      });
      dialogOpen.mockReturnValue({ afterClosed: () => of({ file }) });
      const dispatchSpy = vi.spyOn(storeMock, 'dispatch');
      render('https://icons.example', true);

      fixture.nativeElement.querySelector('#card-logo-icon-search').click();

      expect(dialogOpen).toHaveBeenCalledWith(
        IconSearchDialogComponent,
        expect.objectContaining({
          data: {
            query: 'Repo',
            apiUrl: 'https://icons.example',
            color: '#d40c0c',
          },
        }),
      );
      expect(dispatchSpy).toHaveBeenCalledWith(
        CardsActions.setLogo({ id: 1, file }),
      );
    });

    it('leaves the logo alone when the dialog is dismissed', () => {
      dialogOpen.mockReturnValue({ afterClosed: () => of(undefined) });
      const dispatchSpy = vi.spyOn(storeMock, 'dispatch');
      render('https://icons.example', true);

      fixture.nativeElement.querySelector('#card-logo-icon-search').click();

      expect(dispatchSpy).not.toHaveBeenCalledWith(
        expect.objectContaining({
          type: CardsActions.setLogo({ id: 1, file: new File([], 'x.svg') })
            .type,
        }),
      );
    });
  });
});
