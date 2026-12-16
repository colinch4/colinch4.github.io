const archive = document.querySelector('#archive-search');
const form = archive.querySelector('form');
const field = archive.querySelector('input');
const period = archive.querySelector('select');
const status = archive.querySelector('[role="status"]');
const results = document.querySelector('#search-results');
const recent = document.querySelector('#archive-recent');
const more = document.querySelector('#search-more');
const batchSize = 24;
const concurrency = 6;

let activeSearch;
let matches = [];
let shown = 0;
let revision = 0;

const catalogUrl = new URL(archive.dataset.index, location.href);
const monthCache = new Map();

async function readIndex(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error('Search index unavailable');
  return response.json();
}

const catalog = readIndex(catalogUrl);
catalog.then(months => {
  for (const month of months) {
    period.add(new Option(month.replace('-', '.'), month));
  }
  period.value = new URLSearchParams(location.search).get('month') || '';
}).catch(() => {});

function normalize(value) {
  return (value || '').normalize('NFKC').toLocaleLowerCase().trim();
}

async function loadMonth(month, signal) {
  if (monthCache.has(month)) return monthCache.get(month);
  const url = new URL('search-' + month + '.json', catalogUrl);
  const data = await readIndex(url, { signal });
  monthCache.set(month, data);
  return data;
}

async function loadMonthsParallel(months, signal, onProgress) {
  const loaded = new Array(months.length);
  let cursor = 0;
  let done = 0;

  async function worker() {
    while (cursor < months.length) {
      const idx = cursor++;
      loaded[idx] = await loadMonth(months[idx], signal);
      done += 1;
      onProgress(done, months.length);
    }
  }

  const workers = Array.from({ length: Math.min(concurrency, months.length) }, worker);
  await Promise.all(workers);
  return loaded;
}

function scorePost(post, rawQuery, terms, normalizedTag) {
  const tags = (post.tags || []).map(normalize);
  if (normalizedTag && !tags.includes(normalizedTag)) return -1;

  const title = normalize(post.title);
  const desc = normalize(post.desc || '');
  const tagText = tags.join(' ');
  const combined = title + ' ' + tagText + ' ' + desc;

  if (terms.length && !terms.every(term => combined.includes(term))) return -1;

  let score = 0;
  if (rawQuery && title.includes(rawQuery)) score += 60;
  if (terms.length && terms.every(term => title.includes(term))) score += 35;
  for (const term of terms) {
    if (title.includes(term)) score += 12;
    if (tags.some(t => t === term || t.includes(term))) score += 10;
    if (desc.includes(term)) score += 4;
  }
  if ((post.lastmod || post.date || '') >= '2026-01-01') score += 18;
  if (post.ni) score -= 25;
  return score;
}

function showBatch() {
  const frag = document.createDocumentFragment();
  for (const item of matches.slice(shown, shown + batchSize)) {
    const post = item.post;
    const row = document.createElement('li');
    const date = document.createElement('time');
    date.dateTime = post.date;
    date.textContent = post.date.replaceAll('-', '.');

    const box = document.createElement('div');
    box.className = 'article-item';

    const link = document.createElement('a');
    link.href = post.url;
    link.textContent = post.title;
    box.appendChild(link);

    if (post.desc) {
      const p = document.createElement('p');
      p.className = 'article-desc';
      p.textContent = post.desc;
      box.appendChild(p);
    }

    if (post.tags && post.tags.length) {
      const meta = document.createElement('div');
      meta.className = 'result-tags';
      for (const t of post.tags.slice(0, 4)) {
        const badge = document.createElement('span');
        badge.textContent = '#' + t;
        meta.appendChild(badge);
      }
      box.appendChild(meta);
    }

    row.append(date, box);
    frag.appendChild(row);
  }
  results.appendChild(frag);
  shown = results.children.length;
  more.hidden = shown >= matches.length;
}

async function search() {
  const request = ++revision;
  activeSearch?.abort();
  const controller = new AbortController();
  activeSearch = controller;

  const params = new URLSearchParams(location.search);
  const query = params.get('q') || '';
  const tag = params.get('tag') || '';
  const month = params.get('month') || '';
  period.value = month;
  field.value = query;

  const rawQuery = normalize(query);
  const terms = rawQuery.split(/\s+/).filter(Boolean);
  const hasFilter = Boolean(terms.length || tag);

  recent.hidden = hasFilter;
  status.hidden = !hasFilter;
  results.hidden = !hasFilter;
  results.replaceChildren();
  more.hidden = true;
  if (!hasFilter) return;

  status.textContent = '게시글을 검색하는 중이다.';
  try {
    const months = (await catalog).filter(value => !month || value === month);
    if (request !== revision) return;
    const normalizedTag = normalize(tag);

    const chunks = await loadMonthsParallel(months, controller.signal, (done, total) => {
      if (request === revision && total > 1 && done < total) {
        status.textContent = '검색 인덱스 로딩 · ' + done + ' / ' + total;
      }
    });
    if (request !== revision) return;

    const scored = [];
    for (const posts of chunks) {
      for (const post of posts) {
        const score = scorePost(post, rawQuery, terms, normalizedTag);
        if (score >= 0) scored.push({ score, post });
      }
    }

    scored.sort((a, b) => {
      if (b.score !== a.score) return b.score - a.score;
      const da = a.post.lastmod || a.post.date || '';
      const db = b.post.lastmod || b.post.date || '';
      return db.localeCompare(da);
    });

    matches = scored;
    shown = 0;
    const label = [];
    if (tag) label.push(tag + ' 태그');
    if (query) label.push('"' + query + '"');
    status.textContent = matches.length
      ? (label.length ? label.join(' · ') + ' — ' : '') + matches.length.toLocaleString() + '개 글 (관련도순)'
      : '일치하는 글이 없다. 다른 검색어를 입력해 보자.';
    showBatch();
  } catch (err) {
    if (request === revision && err.name !== 'AbortError') {
      status.textContent = '게시글을 불러오지 못했다. 다시 검색해 보자.';
    }
  }
}

form.addEventListener('submit', event => {
  event.preventDefault();
  const url = new URL(form.action);
  const q = field.value.trim();
  if (q) url.searchParams.set('q', q);
  if (period.value) url.searchParams.set('month', period.value);
  history.pushState(null, '', url);
  search();
});
window.addEventListener('popstate', search);
more.addEventListener('click', () => {
  const firstNew = shown;
  showBatch();
  results.children[firstNew]?.querySelector('a')?.focus();
});
search();
