import { getCollection, type CollectionEntry } from 'astro:content';
import taxonomy from '../data/taxonomy.json';

export type Post = CollectionEntry<'posts'>;
export type Page = CollectionEntry<'pages'>;

export const SITE = {
  title: 'Erasing Shame',
  tagline: 'honesty that nurtures healthy living',
  description:
    'Erasing Shame podcast is about honest talk for healthy living—mentally, emotionally, relationally, personally, and spiritually—compassion and care for everyone.',
  logo: '/wp-content/uploads/2018/06/erasing-shame-250px-white.png',
  email: 'hello@erasingshame.com',
};

/** Google Analytics 4 measurement ID. Loaded on every page of the production build. */
export const GA_ID = 'G-VWCGD90C70';

/**
 * Contact form on /contact/. Web3Forms emails each message to the address its access key was created for.
 * The key is meant to be public. While it is empty, the page shows the email address instead of the form.
 */
export const CONTACT_FORM = {
  accessKey: '5ed23d0e-5aed-4794-807b-1942ae988fbd',
  // Web3Forms' shared hCaptcha key for free plans.
  hcaptchaSitekey: '50b2fe65-b00b-4b9e-ad62-3ba471098be2',
};

export const NAV = [
  {
    label: 'About',
    href: '/about/',
    children: [
      { label: 'Contact', href: '/contact/' },
      { label: 'FAQs', href: '/about/faqs/' },
      { label: 'History', href: '/about/history/' },
    ],
  },
  {
    label: 'Episodes',
    href: '/show/',
    children: [
      { label: 'Latest Episodes', href: '/latest-episodes/' },
      { label: 'Previous Seasons', href: '/about/history/' },
      { label: 'Mental Health Series', href: '/mental-health-asian-americans/' },
    ],
  },
  {
    label: 'Resources',
    href: '/resources/',
    children: [
      { label: 'Articles', href: '/category/articles/' },
      { label: 'Films', href: '/asian-american-mental-health-documentaries/' },
    ],
  },
  { label: 'Donate', href: 'https://camh.network/donation' },
];

export const SUBSCRIBE = [
  { label: 'Spotify', href: 'https://open.spotify.com/show/25POs60z8i5rgQ0DzCB8kd' },
  { label: 'Apple Podcasts', href: 'https://podcasts.apple.com/us/podcast/erasing-shame/id1343617731?ls=1' },
  { label: 'YouTube', href: 'https://www.youtube.com/erasingshame/' },
  { label: 'Amazon Music', href: 'https://music.amazon.com/podcasts/e2029be6-d330-4ad0-ac1c-f88446ec3d62/erasing-shame' },
  { label: 'RSS', href: 'https://anchor.fm/s/dd1d1fb8/podcast/rss' },
];

export const SOCIAL = [
  { label: 'Instagram', href: 'https://www.instagram.com/erasingshame/' },
  { label: 'YouTube', href: 'https://www.youtube.com/user/erasingshame/' },
  { label: 'Facebook', href: 'https://facebook.com/erasingshame' },
  { label: 'Email', href: 'mailto:hello@erasingshame.com' },
];

// ---------------------------------------------------------------- URLs
const BASE = import.meta.env.BASE_URL.replace(/\/$/, '');

/** Prefix a root-relative path with the deploy base (no-op on the custom domain). */
export function url(path: string): string {
  if (!path.startsWith('/') || path.startsWith('//')) return path;
  return BASE + path;
}

/** Rewrite root-relative links inside rendered HTML so they work under a base path too. */
export function fixHtml(html: string): string {
  if (!BASE) return html;
  return html.replace(/(\s(?:href|src|action|poster)=["'])\/(?!\/)/g, `$1${BASE}/`);
}

// ---------------------------------------------------------------- taxonomy
export type Category = { slug: string; name: string; parent: string | null; description?: string };
export const CATEGORIES: Category[] = taxonomy.categories as Category[];
export const TAGS: { slug: string; name: string }[] = taxonomy.tags;

export const catBySlug = (s: string) => CATEGORIES.find((c) => c.slug === s);

/** WordPress-style category path: parent/child */
export function categoryPath(slug: string): string {
  const parts: string[] = [];
  let c = catBySlug(slug);
  while (c) {
    parts.unshift(c.slug);
    c = c.parent ? catBySlug(c.parent) : undefined;
  }
  return parts.join('/');
}

export function isEpisode(p: Post): boolean {
  return p.data.categories.some((c) => c === 'episodes' || catBySlug(c)?.parent === 'episodes');
}

/** Short label for a card: the most specific category name. */
export function postLabel(p: Post): string {
  const cats = p.data.categories.map(catBySlug).filter(Boolean) as Category[];
  const season = cats.find((c) => c.parent === 'episodes');
  if (season) return season.name;
  const other = cats.find((c) => c.slug !== 'episodes');
  if (other) return other.name;
  return isEpisode(p) ? 'Episode' : 'Article';
}

// ---------------------------------------------------------------- data access
let _posts: Post[] | null = null;
export async function getPosts(): Promise<Post[]> {
  if (!_posts) {
    _posts = (await getCollection('posts', (p) => !p.data.draft)).sort(
      (a, b) => b.data.date.valueOf() - a.data.date.valueOf(),
    );
  }
  return _posts;
}

export async function getEpisodes(): Promise<Post[]> {
  return (await getPosts()).filter(isEpisode);
}

export function thumbnailFor(p: Post | Page): string | undefined {
  if (p.data.thumbnail) return p.data.thumbnail;
  if (p.data.youtube) return `https://i.ytimg.com/vi/${p.data.youtube}/hqdefault.jpg`;
  return undefined;
}

export function formatDate(d: Date): string {
  return d.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' });
}

/** URL path of a page without slashes at the ends. The home page's is ''. */
export const pagePath = (p: Page) => p.data.path ?? p.id;

export const postUrl = (p: Post) => `/${p.id}/`;

// ---------------------------------------------------------------- body rendering
export type Segment = { type: 'html'; html: string } | { type: 'list'; count: number; layout: string } | { type: 'contact-form' };

/** Split rendered HTML on episode-list and contact-form markers. */
export function segments(html: string): Segment[] {
  const out: Segment[] = [];
  const re = /<p>%%(?:EPISODE_LIST:(\d+|all):(\w+)|CONTACT_FORM)%%<\/p>/g;
  let last = 0;
  let m: RegExpExecArray | null;
  while ((m = re.exec(html))) {
    out.push({ type: 'html', html: fixHtml(html.slice(last, m.index)) });
    if (!m[1]) out.push({ type: 'contact-form' });
    else out.push({ type: 'list', count: m[1] === 'all' ? Infinity : Number(m[1]), layout: m[2] });
    last = m.index + m[0].length;
  }
  out.push({ type: 'html', html: fixHtml(html.slice(last)) });
  return out;
}
