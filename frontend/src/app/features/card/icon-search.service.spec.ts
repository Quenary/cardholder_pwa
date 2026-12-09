import {
  IconSearchService,
  brandIconColor,
  brandIconSearchUrl,
  brandIconSvgUrl,
  parseBrandIconId,
} from './icon-search.service';

describe('brandIconColor', () => {
  it.each([
    ['simple-icons', '#057eff', '#057eff'],
    ['thesvg', '#abc', '#aabbcc'],
    ['arcticons', null, '#212121'],
    ['arcticons', 'red', '#212121'],
    ['thesvg-color', '#057eff', null],
  ])('%s with %s', (prefix, cardColor, expected) => {
    expect(brandIconColor(prefix, cardColor)).toBe(expected);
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
    ['simple-icons', 'lidl', '#057eff', '#057eff'],
    ['thesvg-color', 'lidl', '#057eff', null],
    ['arcticons', 'lidl', null, '#212121'],
  ])('svg url for %s', (prefix, name, cardColor, color) => {
    const url = new URL(
      brandIconSvgUrl('https://api.iconify.design', prefix, name, cardColor),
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

    const icons = await service.search(
      'https://api.iconify.design',
      'Lidl',
      '#112233',
    );

    expect(icons.map((icon) => icon.id)).toEqual([
      'simple-icons:lidl',
      'thesvg-color:lidl',
    ]);
    expect(new URL(icons[0].previewUrl).searchParams.get('color')).toBe(
      '#112233',
    );
    expect(new URL(icons[1].previewUrl).searchParams.get('color')).toBeNull();
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/search?'),
      expect.objectContaining({ credentials: 'omit' }),
    );
    expect(fetchMock.mock.calls[0][1].headers).not.toHaveProperty(
      'Authorization',
    );

    fetchMock.mockResolvedValueOnce(
      new Response('<svg></svg>', { status: 200 }),
    );
    const file = await service.download(
      'https://api.iconify.design',
      icons[0],
      '#112233',
    );

    expect(file.name).toBe('simple-icons-lidl.svg');
    expect(file.type).toBe('image/svg+xml');
    expect(await file.text()).toBe('<svg></svg>');
    expect(new URL(fetchMock.mock.calls[1][0]).searchParams.get('color')).toBe(
      '#112233',
    );
    expect(fetchMock.mock.calls[1][1]).toEqual(
      expect.objectContaining({ credentials: 'omit' }),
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
      ),
    ).rejects.toThrow('icon download failed');
  });
});
