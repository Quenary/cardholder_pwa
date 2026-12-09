import {
  IconSearchService,
  brandIconColor,
  brandIconSearchUrl,
  brandIconSvgUrl,
  parseBrandIconId,
} from './icon-search.service';

describe('brandIconColor', () => {
  it.each([
    ['simple-icons', '#057eff', null, '#ffffff'],
    ['simple-icons', '#112233', null, '#ffffff'],
    ['thesvg', '#abc', null, '#000000'],
    ['simple-icons', '#057eff', '#c62828', '#c62828'],
    ['arcticons', null, null, '#212121'],
    ['arcticons', 'red', null, '#212121'],
    ['thesvg-color', '#057eff', '#c62828', null],
  ])('%s chip %s glyph %s', (prefix, chipColor, glyphColor, expected) => {
    expect(brandIconColor(prefix, chipColor, glyphColor)).toBe(expected);
  });
});

describe('brand icon urls', () => {
  it('limits search to the brand sets', () => {
    const url = new URL(
      brandIconSearchUrl('https://api.iconify.design/', 'Lidl'),
    );

    expect(url.origin + url.pathname).toBe('https://api.iconify.design/search');
    expect(url.searchParams.get('query')).toBe('Lidl');
    expect(url.searchParams.get('prefixes')).toBe(
      'simple-icons,thesvg,thesvg-color,arcticons',
    );
    expect(url.searchParams.get('limit')).toBe('32');
  });

  it.each([
    ['simple-icons', 'lidl', '#057eff', null, '#ffffff'],
    ['simple-icons', 'lidl', '#112233', '#c62828', '#c62828'],
    ['thesvg-color', 'lidl', '#057eff', '#c62828', null],
    ['arcticons', 'lidl', null, null, '#212121'],
  ])('svg url for %s', (prefix, name, chipColor, glyphColor, color) => {
    const url = new URL(
      brandIconSvgUrl(
        'https://api.iconify.design',
        prefix,
        name,
        chipColor,
        glyphColor,
      ),
    );

    expect(url.origin + url.pathname).toBe(
      `https://api.iconify.design/${prefix}/${name}.svg`,
    );
    expect(url.searchParams.get('color')).toBe(color);
  });
});

describe('parseBrandIconId', () => {
  it.each([
    ['simple-icons:lidl', { prefix: 'simple-icons', name: 'lidl' }],
    ['mdi:home', null],
    ['simple-icons:', null],
    ['simple-icons:../../etc', null],
  ])('%s', (id, expected) => {
    expect(parseBrandIconId(id)).toEqual(expected);
  });
});

describe('IconSearchService', () => {
  const service = new IconSearchService();
  const fetchMock = vi.fn();

  beforeEach(() => {
    fetchMock.mockReset();
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('searches and downloads without sending credentials', async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          icons: ['simple-icons:lidl', 'mdi:home', 'thesvg-color:lidl'],
        }),
        { status: 200 },
      ),
    );

    const icons = await service.search('https://api.iconify.design', 'Lidl');

    expect(icons.map((icon) => icon.id)).toEqual([
      'simple-icons:lidl',
      'thesvg-color:lidl',
    ]);
    expect(new URL(icons[0].previewUrl).searchParams.get('color')).toBeNull();
    expect(new URL(icons[1].previewUrl).searchParams.get('color')).toBeNull();
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/search?'),
      expect.objectContaining({ credentials: 'omit' }),
    );
    expect(fetchMock.mock.calls[0][1].headers).not.toHaveProperty(
      'Authorization',
    );

    fetchMock.mockResolvedValueOnce(
      new Response('<svg><path fill="currentColor"/></svg>', { status: 200 }),
    );
    const file = await service.download(
      'https://api.iconify.design',
      icons[0],
      '#112233',
      null,
    );

    expect(file.name).toBe('simple-icons-lidl.svg');
    expect(file.type).toBe('image/svg+xml');
    expect(await file.text()).toBe('<svg><path fill="#ffffff"/></svg>');
    expect(new URL(fetchMock.mock.calls[1][0]).searchParams.get('color')).toBe(
      null,
    );
    expect(fetchMock.mock.calls[1][1]).toEqual(
      expect.objectContaining({ credentials: 'omit' }),
    );
  });

  it('bakes an explicit glyph color into the svg', async () => {
    fetchMock.mockResolvedValueOnce(
      new Response('<svg><path fill="currentColor"/></svg>', { status: 200 }),
    );

    const file = await service.download(
      'https://api.iconify.design',
      {
        id: 'simple-icons:lidl',
        prefix: 'simple-icons',
        name: 'lidl',
        previewUrl: '',
      },
      '#112233',
      '#c62828',
    );

    expect(await file.text()).toBe('<svg><path fill="#c62828"/></svg>');
    expect(new URL(fetchMock.mock.calls[0][0]).searchParams.has('color')).toBe(
      false,
    );
  });

  it('rejects a download that is not an svg', async () => {
    fetchMock.mockResolvedValueOnce(
      new Response('<html></html>', { status: 200 }),
    );

    await expect(
      service.download(
        'https://api.iconify.design',
        {
          id: 'simple-icons:lidl',
          prefix: 'simple-icons',
          name: 'lidl',
          previewUrl: '',
        },
        null,
        null,
      ),
    ).rejects.toThrow('icon download failed');
  });
});
