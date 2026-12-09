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
 * Color query for a monochrome set. Color sets stay untouched.
 * An empty or invalid card color falls back to a dark glyph so it stays
 * visible on the white logo chip.
 */
export const brandIconColor = (
  prefix: string,
  cardColor: string | null,
): string | null => {
  if (!MONOCHROME_PREFIXES.has(prefix)) {
    return null;
  }
  return (cardColor && expandHex(cardColor)) || FALLBACK_COLOR;
};

export const brandIconSvgUrl = (
  apiUrl: string,
  prefix: string,
  name: string,
  cardColor: string | null,
): string => {
  const url = joinApi(
    apiUrl,
    `${encodeURIComponent(prefix)}/${encodeURIComponent(name)}.svg`,
  );
  const color = brandIconColor(prefix, cardColor);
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

const toIcons = (
  apiUrl: string,
  ids: readonly string[],
  cardColor: string | null,
): IBrandIcon[] => {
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
      previewUrl: brandIconSvgUrl(
        apiUrl,
        parsed.prefix,
        parsed.name,
        cardColor,
      ),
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
    cardColor: string | null,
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
    return toIcons(apiUrl, icons, cardColor);
  }

  async download(
    apiUrl: string,
    icon: IBrandIcon,
    cardColor: string | null,
    signal?: AbortSignal,
  ): Promise<File> {
    const response = await fetch(
      brandIconSvgUrl(apiUrl, icon.prefix, icon.name, cardColor),
      { signal, credentials: 'omit' },
    );
    if (!response.ok) {
      throw new Error('icon download failed');
    }
    const body = await response.text();
    if (body.length > MAX_SVG_LENGTH || !body.includes('<svg')) {
      throw new Error('icon download failed');
    }
    return new File([body], `${icon.prefix}-${icon.name}.svg`, {
      type: 'image/svg+xml',
    });
  }
}
