const paths = {
  mark:'M12 1 22 7v10l-10 6L2 17V7z M7 15V9l5-3 5 3v6l-5 3v-6l5-3 M7 9l5 3',
  key:'M14.5 13a5.5 5.5 0 1 0-3.5-3.5L2 18.5V22h4v-3h3v-3z M17 6l1 1',
  lock:'M7 10V7a5 5 0 0 1 10 0v3 M5 10h14v11H5z M12 14v3',
  help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9a3 3 0 1 1 5 2c-2 1-2 2-2 3 M12 17v.1',
  arrow:'M3 12h18m-7-7 7 7-7 7', back:'M21 12H3m7-7-7 7 7 7',
  diamond:'M12 2 22 12 12 22 2 12z M12 8l4 4-4 4-4-4z',
  layers:'M12 3 2 8l10 5 10-5z M2 12l10 5 10-5 M2 16l10 5 10-5',
  down:'M6 9l6 6 6-6', close:'M6 6l12 12M6 18 18 6', menu:'M3 6h18M3 12h18M3 18h12',
  grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  pulse:'M1 12h5l4-9 4 18 4-9h5', check:'M3 12l6 6L21 5',
  scan:'M3 8V3h5m8 0h5v5m0 8v5h-5m-8 0H3v-5M2 12h20',
  link:'M13 4h7v7M20 4 10 14M10 5H4v15h15v-6',
  light:'M9 18c0-4-4-4-4-9a7 7 0 1 1 14 0c0 5-4 5-4 9z M10 21h4',
  audio:'M3 9h4l6-5v16l-6-5H3z M16 9q3 3 0 6 M19 6q6 6 0 12',
  mute:'M3 9h4l6-5v16l-6-5H3z M17 10l5 5m0-5-5 5',
  redo:'M4 4v6h6 M4 10a8.5 8.5 0 1 1 1 7',
  chip:'M5 5h14v14H5z M9 9h6v6H9z M9 2v3m6-3v3m-6 14v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3'
}
function icon(name) {
  return `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name]}"/></svg>`
}
// Text from puzzles, links and saved games is always escaped.
function esc(v) {
  return String(v ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
    .replaceAll('"','&quot;').replaceAll("'",'&#39;')
}
function text(v) {
  if (Array.isArray(v)) return v.map(text).join(' &nbsp;←&nbsp; ')
  return `<bdi dir="auto">${esc(v)}</bdi>`
}
function link(item) {
  if (!item || !/^https:\/\//i.test(item.url)) return ''
  return `<a class="link" href="${esc(item.url)}" target="_blank" rel="noopener noreferrer">${text(item.title)} ${icon('link')}</a>`
}
