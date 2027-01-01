// "Insert" menu items for the post editor. Each writes the same HTML the existing posts use.
// Patterns match only that exact HTML, so older embeds with other attributes stay untouched.

const ALLOW_SPOTIFY = 'autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture';
const ALLOW_YOUTUBE =
  'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture';

/** Accept a pasted link or a bare ID. */
const spotifyId = (v = '') => (v.match(/episode\/([A-Za-z0-9]+)/) || [, v.trim()])[1];
const youtubeId = (v = '') =>
  (v.match(/(?:v=|youtu\.be\/|embed\/|live\/|shorts\/)([\w-]{11})/) || [, v.trim()])[1];

CMS.registerEditorComponent({
  id: 'spotify',
  label: 'Spotify episode',
  icon: 'podcasts',
  fields: [
    {
      name: 'id',
      label: 'Spotify episode link',
      hint: 'Paste the link from open.spotify.com/episode/…',
      pattern: ['^\\s*(https://open\\.spotify\\.com/\\S*episode/[A-Za-z0-9]+\\S*|[A-Za-z0-9]{22})\\s*$', 'Use an open.spotify.com/episode/… link'],
    },
  ],
  pattern:
    /^<figure class="embed embed-audio"><iframe src="https:\/\/open\.spotify\.com\/embed\/episode\/(?<id>[A-Za-z0-9]+)" title="Spotify player" height="152" loading="lazy" allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture"><\/iframe><\/figure>$/m,
  toBlock: ({ id }) =>
    `<figure class="embed embed-audio"><iframe src="https://open.spotify.com/embed/episode/${spotifyId(id)}" title="Spotify player" height="152" loading="lazy" allow="${ALLOW_SPOTIFY}"></iframe></figure>`,
  toPreview: ({ id }) => `<p>🎧 Spotify episode: ${spotifyId(id)}</p>`,
});

CMS.registerEditorComponent({
  id: 'youtube',
  label: 'YouTube video',
  icon: 'youtube_activity',
  fields: [
    {
      name: 'id',
      label: 'YouTube link',
      hint: 'Paste the video link.',
      pattern: ['^\\s*(https?://\\S*(v=|youtu\\.be/|embed/|live/|shorts/)[\\w-]{11}\\S*|[\\w-]{11})\\s*$', 'Use a YouTube video link'],
    },
  ],
  pattern:
    /^<figure class="embed embed-video"><iframe src="https:\/\/www\.youtube-nocookie\.com\/embed\/(?<id>[\w-]{11})" title="YouTube video" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen><\/iframe><\/figure>$/m,
  toBlock: ({ id }) =>
    `<figure class="embed embed-video"><iframe src="https://www.youtube-nocookie.com/embed/${youtubeId(id)}" title="YouTube video" loading="lazy" allow="${ALLOW_YOUTUBE}" allowfullscreen></iframe></figure>`,
  toPreview: ({ id }) => `<p>▶️ YouTube video: ${youtubeId(id)}</p>`,
});
