const PALETTE = [
  '#00539b',
  '#c8102e',
  '#00843d',
  '#e87722',
  '#5b2a86',
  '#007a87',
  '#a4123f',
  '#37474f',
];

/** Color of a card: its brand color, or one derived from the name. */
export const cardColor = (card: {
  color?: string | null;
  name?: string | null;
}): string => {
  if (card.color) return card.color;
  let hash = 0;
  for (const c of (card.name ?? '').toLowerCase()) {
    hash = (hash * 31 + c.charCodeAt(0)) >>> 0;
  }
  return PALETTE[hash % PALETTE.length];
};

/** Very light tint of a color, used behind logos and around codes. */
export const pastel = (hex: string, white = 0.82): string => {
  let value = hex.slice(1);
  if (value.length === 3) {
    value = [...value].map((c) => c + c).join('');
  }
  const channels = [0, 2, 4].map((i) => {
    const c = parseInt(value.slice(i, i + 2), 16);
    return Math.round(c + (255 - c) * white)
      .toString(16)
      .padStart(2, '0');
  });
  return `#${channels.join('')}`;
};

/** The color as text on a light background: pale brands are darkened. */
export const readable = (hex: string): string => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const light = (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.55;
  return light ? pastel(hex, 0).replace(/[0-9a-f]{2}/g, darken) : hex;
};

const darken = (pair: string): string =>
  Math.round(parseInt(pair, 16) * 0.55)
    .toString(16)
    .padStart(2, '0');
