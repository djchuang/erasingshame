import rss from '@astrojs/rss';
import type { APIContext } from 'astro';
import { getPosts, SITE } from '../lib/site';

export async function GET(context: APIContext) {
  const posts = await getPosts();
  return rss({
    title: SITE.title,
    description: SITE.tagline,
    site: new URL(import.meta.env.BASE_URL, context.site),
    trailingSlash: true,
    items: posts.slice(0, 50).map((p) => ({
      title: p.data.title,
      pubDate: p.data.date,
      description: p.data.description,
      link: `${p.data.slug}/`,
    })),
  });
}
