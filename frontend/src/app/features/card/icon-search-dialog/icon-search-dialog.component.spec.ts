import { TestBed } from '@angular/core/testing';
import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
import { provideTranslateService } from '@ngx-translate/core';
import { createMatDialogRefMock } from 'src/testing';
import { IBrandIcon, IconSearchService } from '../icon-search.service';
import {
  IconSearchDialogComponent,
  IIconSearchDialogResult,
} from './icon-search-dialog.component';

const hit: IBrandIcon = {
  id: 'simple-icons:lidl',
  prefix: 'simple-icons',
  name: 'lidl',
  previewUrl: 'https://api.iconify.design/simple-icons/lidl.svg',
};

describe('IconSearchDialogComponent', () => {
  const file = new File(['<svg></svg>'], 'simple-icons-lidl.svg', {
    type: 'image/svg+xml',
  });

  const setup = () => {
    const dialogRef = createMatDialogRefMock<IIconSearchDialogResult>();
    const iconSearchService = {
      search: vi.fn().mockResolvedValue([hit]),
      download: vi.fn().mockResolvedValue(file),
    };
    TestBed.configureTestingModule({
      imports: [IconSearchDialogComponent],
      providers: [
        provideTranslateService(),
        { provide: MatDialogRef, useValue: dialogRef },
        {
          provide: MAT_DIALOG_DATA,
          useValue: {
            query: 'Lidl',
            apiUrl: 'https://api.iconify.design',
            color: '#112233',
          },
        },
        { provide: IconSearchService, useValue: iconSearchService },
      ],
    });
    const fixture = TestBed.createComponent(IconSearchDialogComponent);
    fixture.detectChanges();
    return { fixture, dialogRef, iconSearchService };
  };

  afterEach(() => TestBed.resetTestingModule());

  it('closes with the svg when an icon is chosen', async () => {
    const { fixture, dialogRef, iconSearchService } = setup();

    await fixture.whenStable();
    fixture.detectChanges();
    fixture.nativeElement.querySelector('.icon-search-item').click();
    await fixture.whenStable();

    expect(iconSearchService.download).toHaveBeenCalledWith(
      'https://api.iconify.design',
      hit,
      '#112233',
    );
    expect(dialogRef.close).toHaveBeenCalledWith({ file });
  });

  it('closes without a file', () => {
    const { fixture, dialogRef, iconSearchService } = setup();

    fixture.componentInstance['onClose']();

    expect(dialogRef.close).toHaveBeenCalledWith();
    expect(iconSearchService.download).not.toHaveBeenCalled();
  });
});
