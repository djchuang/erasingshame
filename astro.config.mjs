// @ts-check
import { defineConfig } from 'astro/config';

// SITE_URL / BASE_PATH are set by the GitHub Actions workflow.
// With a custom domain (erasingshame.com) the base is "/", so every old WordPress URL keeps working.
// Without one, GitHub Pages serves the preview at https://djchuang.github.io/erasingshame/.
export default defineConfig({
  site: process.env.SITE_URL || 'https://erasingshame.com',
  base: process.env.BASE_PATH || '/',
  trailingSlash: 'always',
  build: { format: 'directory' },
});
