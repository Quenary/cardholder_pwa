import { Injectable } from '@angular/core';

const BRAND_ICON_PREFIXES = [
  'simple-icons',
  'thesvg',
  'thesvg-color',
  'arcticons',
] as const;

const MONOCHROME_PREFIXES = new Set<string>([
  'simple-icons',
  'thesvg',
  'arcticons',
]);

const SEARCH_LIMIT = 32;
const FALLBACK_COLOR = '#212121';
const MAX_SVG_LENGTH = 2 * 1024 * 1024;
const ICON_NAME = /^[a-z0-9_-]+$/i;
const HEX_COLOR = /^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/;

export interface IBrandIcon {
  id: string;
  prefix: string;
  name: string;
  previewUrl: string;
}

const joinApi = (apiUrl: string, path: string): URL => {
  const base = apiUrl.trim().replace(/\/+$/, '');
  return new URL(`${base}/${path}`);
};

const expandHex = (color: string): string | null => {
  const match = HEX_COLOR.exec(color);
  if (!match) {
    return null;
  }
  const hex = match[0].slice(1);
  if (hex.length === 3) {
    return `#${hex[0]}${hex[0]}${hex[1]}${hex[1]}${hex[2]}${hex[2]}`;
  }
  return `#${hex}`;
};

/**
 * Black or white against an expanded `#rrggbb`, same threshold as
 * `GetOnColorPipe` (relative luminance above 0.5 is black).
 */
const onColor = (expanded: string): string => {
  const r = parseInt(expanded.slice(1, 3), 16) / 255;
  const g = parseInt(expanded.slice(3, 5), 16) / 255;
  const b = parseInt(expanded.slice(5, 7), 16) / 255;
  const luminance = 0.299 * r + 0.587 * g + 0.114 * b;
  return luminance > 0.5 ? '#000000' : '#ffffff';
};

/**
 * Chip behind a logo. An empty or invalid color stays white, which is also
 * the background the fallback glyph is drawn for.
 */
export const logoChipBackground = (color: string | null): string =>
  (color && expandHex(color)) || '#fff';

/**
 * Color query for a monochrome set. Color sets stay untouched.
 * An explicit glyph color wins. Otherwise the glyph contrasts with the chip,
 * and an empty or invalid chip color falls back to a dark glyph.
 */
export const brandIconColor = (
  prefix: string,
  chipColor: string | null,
  glyphColor: string | null,
): string | null => {
  if (!MONOCHROME_PREFIXES.has(prefix)) {
    return null;
  }
  const glyph = glyphColor && expandHex(glyphColor);
  if (glyph) {
    return glyph;
  }
  const chip = chipColor && expandHex(chipColor);
  if (!chip) {
    return FALLBACK_COLOR;
  }
  return onColor(chip);
};

/** SVG address with no color query, so a preview can be cached and tinted locally. */
export const brandIconAssetUrl = (
  apiUrl: string,
  prefix: string,
  name: string,
): string =>
  joinApi(
    apiUrl,
    `${encodeURIComponent(prefix)}/${encodeURIComponent(name)}.svg`,
  ).toString();

/**
 * Iconify monochrome SVGs use `currentColor`. Replacing it here avoids a
 * second request per icon: the color query is a different cache key and a
 * full grid of them trips the host rate limit.
 */
export const colorizeMonochromeSvg = (
  svg: string,
  color: string | null,
): string => {
  if (!color || !svg.includes('currentColor')) {
    return svg;
  }
  return svg.replaceAll('currentColor', color);
};

export const brandIconSvgUrl = (
  apiUrl: string,
  prefix: string,
  name: string,
  chipColor: string | null,
  glyphColor: string | null,
): string => {
  const url = joinApi(
    apiUrl,
    `${encodeURIComponent(prefix)}/${encodeURIComponent(name)}.svg`,
  );
  const color = brandIconColor(prefix, chipColor, glyphColor);
  if (color) {
    url.searchParams.set('color', color);
  }
  return url.toString();
};

export const brandIconSearchUrl = (apiUrl: string, query: string): string => {
  const url = joinApi(apiUrl, 'search');
  url.searchParams.set('query', query);
  // `prefix` matches one set. Several sets go in `prefixes`.
  url.searchParams.set('prefixes', BRAND_ICON_PREFIXES.join(','));
  url.searchParams.set('limit', String(SEARCH_LIMIT));
  return url.toString();
};

export const parseBrandIconId = (
  id: string,
): { prefix: string; name: string } | null => {
  const split = id.indexOf(':');
  if (split <= 0 || split === id.length - 1) {
    return null;
  }
  const prefix = id.slice(0, split);
  const name = id.slice(split + 1);
  if (
    !BRAND_ICON_PREFIXES.includes(
      prefix as (typeof BRAND_ICON_PREFIXES)[number],
    ) ||
    !ICON_NAME.test(name)
  ) {
    return null;
  }
  return { prefix, name };
};

const readIcons = (body: unknown): string[] => {
  if (!body || typeof body !== 'object' || !('icons' in body)) {
    return [];
  }
  const icons = body.icons;
  if (!Array.isArray(icons)) {
    return [];
  }
  return icons.filter((item): item is string => typeof item === 'string');
};

const toIcons = (apiUrl: string, ids: readonly string[]): IBrandIcon[] => {
  const icons: IBrandIcon[] = [];
  for (const id of ids) {
    const parsed = parseBrandIconId(id);
    if (!parsed) {
      continue;
    }
    icons.push({
      id,
      prefix: parsed.prefix,
      name: parsed.name,
      previewUrl: brandIconAssetUrl(apiUrl, parsed.prefix, parsed.name),
    });
  }
  return icons;
};

@Injectable({ providedIn: 'root' })
export class IconSearchService {
  /**
   * `fetch`, not `HttpClient`: the auth interceptor attaches the access
   * token to every HttpClient call except `/token`.
   */
  async search(
    apiUrl: string,
    query: string,
    signal?: AbortSignal,
  ): Promise<IBrandIcon[]> {
    const response = await fetch(brandIconSearchUrl(apiUrl, query), {
      signal,
      credentials: 'omit',
      headers: { Accept: 'application/json' },
    });
    if (!response.ok) {
      throw new Error('icon search failed');
    }
    const icons = readIcons(await response.json());
    return toIcons(apiUrl, icons);
  }

  async download(
    apiUrl: string,
    icon: IBrandIcon,
    chipColor: string | null,
    glyphColor: string | null,
    signal?: AbortSignal,
  ): Promise<File> {
    const response = await fetch(
      brandIconAssetUrl(apiUrl, icon.prefix, icon.name),
      { signal, credentials: 'omit' },
    );
    if (!response.ok) {
      throw new Error('icon download failed');
    }
    const body = colorizeMonochromeSvg(
      await response.text(),
      brandIconColor(icon.prefix, chipColor, glyphColor),
    );
    if (body.length > MAX_SVG_LENGTH || !body.includes('<svg')) {
      throw new Error('icon download failed');
    }
    return new File([body], `${icon.prefix}-${icon.name}.svg`, {
      type: 'image/svg+xml',
    });
  }
}
