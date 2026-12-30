import {
  Component,
  effect,
  ElementRef,
  inject,
  model,
  output,
  signal,
  viewChild,
} from '@angular/core';
import { MatButton } from '@angular/material/button';
import {
  MAT_DIALOG_DATA,
  MatDialog,
  MatDialogActions,
  MatDialogContent,
  MatDialogRef,
  MatDialogTitle,
} from '@angular/material/dialog';
import { MatIcon } from '@angular/material/icon';
import Bwip from '@bwip-js/browser';
import { AsyncPipe } from '@angular/common';
import { CardLogoPipe } from '../../pipes/card-logo.pipe';
import { TranslatePipe } from '@ngx-translate/core';
import { ELocalStorageKey } from 'src/app/app.consts';
import { ZxingToBwipMap } from 'src/app/entities/cards/cards-const';
import { ICardBase } from 'src/app/entities/cards/cards-interface';
import { cardColor, pastel, readable } from 'src/app/household/color';

export interface ICardCodeViewerData {
  /**
   * Card data
   */
  card: Partial<ICardBase>;
  /**
   * Scale of the code
   * @default 3
   */
  scale: number;
  /**
   * Color of barcode.
   * It should be valid css color value (not variable).
   * @default value of var(--mat-sys-on-surface)
   */
  color: string;
}

/** How far the sheet must be pulled down to close. */
const CLOSE_AFTER_PX = 90;

/**
 * Barcode drawing component
 */
@Component({
  selector: 'app-card-code-viewer',
  templateUrl: './card-code-viewer.component.html',
  styleUrl: './card-code-viewer.component.scss',
})
export class CardCodeViewerComponent {
  protected readonly matDialog = inject(MatDialog);

  /**
   * Card info
   */
  public readonly card = model<Partial<ICardBase> | null>(null);
  /**
   * Code scale
   * @default 3
   */
  public readonly scale = model<number>(3);
  /**
   * Background color
   */
  public readonly color = model<string>(
    this.getCssVariableValue('--mat-sys-on-surface'),
  );
  /**
   * Event on new code type.
   * @description
   * Decided to use bwip code types instead of zxing.
   * @deprecated
   * Remove it somewhere in the future.
   */
  public readonly OnNewType = output<string>();

  /**
   * Barcode canvas element ref
   */
  protected readonly canvasRef = viewChild.required<
    unknown,
    ElementRef<HTMLCanvasElement>
  >('canvas', { read: ElementRef });

  constructor() {
    effect(() => {
      const card = this.card();
      const scale = this.scale() || 3;
      const color =
        this.color() || this.getCssVariableValue('--mat-sys-on-surface');
      const canvas = this.canvasRef()?.nativeElement;

      if (card && canvas) {
        this.tryDrawCode(canvas, card.code, card.code_type, color, scale);
      }
    });
  }

  protected getCssVariableValue(variable: string): string {
    return getComputedStyle(document.documentElement).getPropertyValue(
      variable,
    );
  }

  protected tryDrawCode(
    canvas: HTMLCanvasElement,
    code: string,
    codeType: string,
    color: string,
    scale: number,
  ): void {
    if (codeType in ZxingToBwipMap) {
      codeType = ZxingToBwipMap[codeType];
      this.OnNewType.emit(codeType);
    }
    try {
      Bwip.toCanvas(canvas, {
        bcid: codeType,
        text: code,
        scale,
        includetext: true,
        textcolor: color,
        barcolor: color,
      });
    } catch (e) {
      const ctx = canvas.getContext('2d');
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      console.error(e);
    }
  }

  protected viewInDialog(): MatDialogRef<
    CardCodeViewerDialogComponent,
    ICardCodeViewerData
  > {
    return this.matDialog.open(CardCodeViewerDialogComponent, {
      width: 'calc(100% - 50px)',
      height: 'calc(100% - 50px)',
      data: {
        card: this.card(),
        scale: this.scale() * 2,
      } as ICardCodeViewerData,
    });
  }
}

@Component({
  selector: 'app-card-code-viewer-dialog',
  imports: [
    MatButton,
    MatIcon,
    MatDialogActions,
    MatDialogContent,
    MatDialogTitle,
    TranslatePipe,
    AsyncPipe,
    CardLogoPipe,
  ],
  template: `
    <mat-dialog-content
      class="mat-dialog-content"
      [class.invert]="invert()"
      [style.background]="background()">
      <span class="handle"></span>
      <div
        class="frame"
        [style.border-color]="accent()">
        <header>
          @if (card() | cardLogo | async; as logo) {
            <img
              class="logo"
              [src]="logo"
              alt="" />
          }
          <h2
            mat-dialog-title
            class="name"
            [style.color]="ink()">
            {{ card()?.name }}
          </h2>
        </header>
        <div class="paper">
          <canvas
            class="canvas"
            #canvas
            (click)="enlarge()">
          </canvas>
        </div>
        <footer>
          <small>{{ 'HOUSEHOLD.SCAN' | translate }}</small>
          <strong>{{ card()?.code }}</strong>
          @if (card()?.description; as d) {
            <pre
              class="desc"
              [innerHTML]="d"></pre>
          }
          @if (card()?.notes; as notes) {
            <p class="desc">{{ notes }}</p>
          }
        </footer>
      </div>
      <!-- A popover sits above everything, whatever moves the sheet. -->
      <div
        #zoom
        class="zoom"
        popover="manual"
        role="button"
        tabindex="0"
        [class.wide]="wide()"
        [attr.aria-label]="'GENERAL.CLOSE' | translate"
        (click)="shrinkBack()"
        (keydown.enter)="shrinkBack()">
        <!-- Its click reaches the layer, which closes. -->
        <button
          type="button"
          class="zoom-close"
          [attr.aria-label]="'GENERAL.CLOSE' | translate">
          <mat-icon>close</mat-icon>
        </button>
        @if (zoomed(); as image) {
          <img
            [src]="image"
            [alt]="card()?.code" />
        }
      </div>
    </mat-dialog-content>
    <mat-dialog-actions
      class="mat-dialog-actions"
      [style.background]="background()">
      <button
        mat-button
        (click)="toggleInvert()">
        <mat-icon>touch_app</mat-icon>
        {{ 'CARDS.VIEWER.INVERT' | translate }}
      </button>
      <button
        mat-flat-button
        (click)="close()">
        {{ 'GENERAL.CLOSE' | translate }}
      </button>
    </mat-dialog-actions>
  `,
  styleUrl: './card-code-viewer-sheet.component.scss',
  host: {
    '(touchstart)': 'dragStart($event)',
    '(touchmove)': 'dragMove($event)',
    '(touchend)': 'dragEnd()',
    '(touchcancel)': 'dragEnd()',
  },
})
export class CardCodeViewerDialogComponent extends CardCodeViewerComponent {
  private readonly matDialogRef = inject(MatDialogRef);
  private readonly data: ICardCodeViewerData = inject(MAT_DIALOG_DATA);
  private readonly elementRef = inject<ElementRef<HTMLElement>>(ElementRef);
  private dragFrom: number | null = null;
  private dragged = 0;
  private readonly zoom = viewChild<ElementRef<HTMLElement>>('zoom');

  /** The code as a picture while it fills the screen. */
  protected readonly zoomed = signal<string | null>(null);
  /** Long barcodes are turned to use the long side of an upright phone. */
  protected readonly wide = signal(false);

  /** Each card remembers on this device how its code was last shown. */
  private readonly invertKey = `${ELocalStorageKey.CODE_COLOR_INVERSION}-${
    (this.data.card as { id?: number }).id ?? this.data.card?.code
  }`;
  protected readonly invert = signal<boolean>(
    localStorage.getItemJson(this.invertKey) === true,
  );

  constructor() {
    super();
    this.card.set(this.data.card);
    this.scale.set(this.data.scale);
    this.color.set(this.data.color ?? '#000000');
    // A sheet rising from the bottom, styled in styles.scss.
    this.matDialogRef.addPanelClass?.('code-sheet');
  }

  protected accent(): string {
    return cardColor(this.card() ?? {});
  }

  protected background(): string {
    return pastel(this.accent(), 0.88);
  }

  protected ink(): string {
    return readable(this.accent());
  }

  protected toggleInvert(): void {
    const invert = !this.invert();
    this.invert.set(invert);
    localStorage.setItemJson(this.invertKey, invert);
  }

  /** Tapping the code shows it as large as the screen allows. */
  protected enlarge(): void {
    const canvas = this.canvasRef().nativeElement;
    this.wide.set(canvas.width > canvas.height * 1.3);
    this.zoomed.set(canvas.toDataURL());
    this.zoom()?.nativeElement.showPopover?.();
  }

  protected shrinkBack(): void {
    this.zoom()?.nativeElement.hidePopover?.();
    this.zoomed.set(null);
  }

  protected close(): void {
    this.matDialogRef.close();
  }

  /** A downward drag from the top of the sheet moves it and closes it. */
  protected dragStart(event: TouchEvent): void {
    const content = this.elementRef.nativeElement.querySelector(
      '.mat-dialog-content',
    );
    this.dragged = 0;
    this.dragFrom =
      !this.zoomed() &&
      event.touches.length === 1 &&
      (content?.scrollTop ?? 0) <= 0
        ? event.touches[0].clientY
        : null;
  }

  protected dragMove(event: TouchEvent): void {
    if (this.dragFrom === null) return;
    const distance = event.touches[0].clientY - this.dragFrom;
    if (distance <= 0 && !this.dragged) return;
    // Otherwise the browser takes the gesture and reloads the page.
    if (event.cancelable) event.preventDefault();
    this.dragged = Math.max(0, distance);
    this.moveSheet(this.dragged);
  }

  protected dragEnd(): void {
    if (this.dragged > CLOSE_AFTER_PX) this.close();
    else if (this.dragged) this.moveSheet(0);
    this.dragFrom = null;
    this.dragged = 0;
  }

  private moveSheet(distance: number): void {
    const element = this.elementRef.nativeElement;
    const pane = element.closest<HTMLElement>('.cdk-overlay-pane') ?? element;
    pane.style.transform = distance ? `translateY(${distance}px)` : '';
  }
}
