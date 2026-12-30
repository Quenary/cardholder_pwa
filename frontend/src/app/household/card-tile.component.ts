import { Component, computed, inject, input } from '@angular/core';
import { AsyncPipe } from '@angular/common';
import { MatIcon } from '@angular/material/icon';
import { ICard } from '../entities/cards/cards-interface';
import { CardLogoPipe } from '../shared/pipes/card-logo.pipe';
import { cardColor, pastel } from './color';
import { holderColor, HoldersService } from './holders.service';

/** Wallet-style tile: the logo, or the shop name on its color. */
@Component({
  selector: 'app-card-tile',
  imports: [AsyncPipe, CardLogoPipe, MatIcon],
  template: `
    <div
      class="face"
      [style.background]="background()">
      @if (card().has_logo) {
        <div class="chip">
          @if (card() | cardLogo | async; as logo) {
            <img
              [src]="logo"
              [alt]="card().name" />
          }
        </div>
      } @else {
        <span>{{ card().name }}</span>
      }
    </div>
    @if (holder(); as h) {
      <span
        class="badge"
        [style.background]="color(h.id)"
        [title]="h.name"
        >{{ h.name.charAt(0).toUpperCase() }}</span
      >
    }
    @if (card().is_favorite) {
      <mat-icon class="star">favorite</mat-icon>
    }
  `,
  styles: `
    :host {
      display: block;
      position: relative;
      aspect-ratio: 1.586;
      border-radius: 16px;
      overflow: hidden;
      box-shadow:
        0 1px 3px rgb(0 0 0 / 14%),
        0 4px 14px rgb(0 0 0 / 8%);
      transition: transform 0.1s;
    }
    :host:active {
      transform: scale(0.97);
    }
    .face {
      display: flex;
      align-items: center;
      justify-content: center;
      width: 100%;
      height: 100%;
      padding: 14px;
      box-sizing: border-box;
      text-align: center;
    }
    .chip {
      display: flex;
      align-items: center;
      justify-content: center;
      width: 68%;
      height: 72%;
    }
    img {
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
      border-radius: 10px;
      /* White logo backgrounds take the tile color: no white box. */
      mix-blend-mode: multiply;
    }
    .face span {
      font-size: clamp(1.05rem, 5vw, 1.4rem);
      color: #111;
      font-weight: 700;
      line-height: 1.15;
      overflow-wrap: anywhere;
    }
    .badge {
      position: absolute;
      right: 6px;
      bottom: 6px;
      display: grid;
      place-items: center;
      width: 22px;
      height: 22px;
      border-radius: 50%;
      border: 2px solid #fff;
      color: #fff;
      font-size: 11px;
      font-weight: 700;
    }
    .star {
      position: absolute;
      top: 6px;
      right: 6px;
      font-size: 16px;
      width: 16px;
      height: 16px;
      color: #ff1744;
      filter: drop-shadow(0 0 2px #fff);
    }
  `,
})
export class CardTileComponent {
  private readonly holders = inject(HoldersService);
  public readonly card = input.required<ICard>();
  protected readonly color = holderColor;
  protected readonly background = computed(() =>
    pastel(cardColor(this.card()), 0.68),
  );
  protected readonly holder = computed(
    () =>
      this.holders.holders().find((h) => h.id === this.card().holder_id) ??
      null,
  );
}
