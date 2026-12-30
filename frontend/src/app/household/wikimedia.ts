export interface IWikiLogo {
  title: string;
  url: string;
}

interface ICommonsPage {
  title: string;
  index: number;
  imageinfo?: { thumburl?: string; mime?: string }[];
}

/**
 * Brand logos from Wikimedia Commons, which covers many local chains the icon
 * sets miss. Thumbnails are PNG or JPEG even when the source is an SVG.
 */
export const searchWikimedia = async (
  query: string,
  signal?: AbortSignal,
): Promise<IWikiLogo[]> => {
  const url = new URL('https://commons.wikimedia.org/w/api.php');
  url.search = new URLSearchParams({
    action: 'query',
    format: 'json',
    origin: '*',
    generator: 'search',
    gsrnamespace: '6',
    gsrlimit: '12',
    gsrsearch: `${query} logo filetype:bitmap|drawing`,
    prop: 'imageinfo',
    iiprop: 'url|mime',
    iiurlwidth: '500',
  }).toString();
  const response = await fetch(url, { signal, credentials: 'omit' });
  if (!response.ok) return [];
  const body = await response.json();
  return (Object.values(body.query?.pages ?? {}) as ICommonsPage[])
    .sort((a, b) => a.index - b.index)
    .filter((page) => page.imageinfo?.[0]?.thumburl)
    .map((page) => ({ title: page.title, url: page.imageinfo[0].thumburl }));
};

export const downloadWikimedia = async (logo: IWikiLogo): Promise<File> => {
  const response = await fetch(logo.url, { credentials: 'omit' });
  if (!response.ok) throw new Error('logo download failed');
  const blob = await response.blob();
  const ext = blob.type === 'image/jpeg' ? 'jpg' : 'png';
  return new File([blob], `wikimedia.${ext}`, { type: blob.type });
};
