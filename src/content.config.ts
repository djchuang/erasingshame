import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const common = {
  title: z.string(),
  wpId: z.number().optional(),
  date: z.coerce.date(),
  modified: z.coerce.date().optional(),
  seoTitle: z.string().optional(),
  description: z.string().optional(),
  thumbnail: z.string().optional(),
  youtube: z.string().optional(),
  audio: z.string().optional(),
  draft: z.boolean().optional(),
};

const posts = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/posts' }),
  schema: z.object({
    ...common,
    // Optional: without it the URL comes from the file name. Use `id`, never `data.slug`, for URLs.
    slug: z.string().optional(),
    categories: z.array(z.string()).default([]),
    tags: z.array(z.string()).default([]),
    comments: z
      .array(z.object({ author: z.string(), date: z.string(), content: z.string() }))
      .optional(),
  }),
});

const pages = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/pages' }),
  schema: z.object({
    ...common,
    date: common.date.optional(),
    // Optional: without it the URL comes from the file's place in the folder. Use `pagePath`, never `data.path`, for URLs.
    path: z.string().optional(),
    menuOrder: z.number().optional(),
  }),
});

export const collections = { posts, pages };
