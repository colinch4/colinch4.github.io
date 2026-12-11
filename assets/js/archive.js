const archive = document.querySelector('#archive-search');
const form = archive.querySelector('form');
const field = archive.querySelector('input');
const period = archive.querySelector('select');
const status = archive.querySelector('[role="status"]');
const results = document.querySelector('#search-results');
const recent = document.querySelector('#archive-recent');
const more = document.querySelector('#search-more');
const batchSize = 24;
let activeSearch;
const catalogUrl = new URL(archive.dataset.index, location.href);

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
let matches = [];
let shown = 0;
let revision = 0;

function normalize(value) {
  return value.normalize('NFKC').toLocaleLowerCase().trim();
}

function showBatch() {
  for (const post of matches.slice(shown, shown + batchSize)) {
    const row = document.createElement('li');
    const date = document.createElement('time');
    date.dateTime = post.date;
    date.textContent = post.date.replaceAll('-', '.');
    const link = document.createElement('a');
    link.href = post.url;
    link.textContent = post.title;
    row.append(date, link);
    results.append(row);
  }
  shown = results.children.length;
  more.hidden = shown === matches.length;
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
  const terms = normalize(query).split(/\s+/).filter(Boolean);
  recent.hidden = Boolean(terms.length || tag);
  status.hidden = !recent.hidden;
  results.hidden = !recent.hidden;
  results.replaceChildren();
  more.hidden = true;
  if (!recent.hidden) return;

  status.textContent = '게시글을 불러오는 중이다.';
  try {
    const months = (await catalog).filter(value => !month || value === month);
    if (request !== revision) return;
    const resultsByMonth = [];
    const normalizedTag = normalize(tag);
    for (const [index, value] of months.entries()) {
      const url = new URL('search-' + value + '.json', catalogUrl);
      const posts = await readIndex(url, { signal: controller.signal });
      if (request !== revision) return;
      resultsByMonth.push(posts.filter(post => {
        const tags = (post.tags || []).map(normalize);
        const searchable = normalize(post.title + ' ' + tags.join(' '));
        return (!normalizedTag || tags.includes(normalizedTag)) &&
          terms.every(term => searchable.includes(term));
      }));
      if (months.length > 1) status.textContent = '검색 중 · ' + (index + 1) + ' / ' + months.length;
    }
    matches = resultsByMonth.flat();
    shown = 0;
    status.textContent = matches.length
      ? (tag ? tag + ' 태그 · ' : '') + matches.length + '개 글'
      : '일치하는 글이 없다. 다른 검색어를 입력해 보자.';
    showBatch();
  } catch {
    if (request === revision) status.textContent = '게시글을 불러오지 못했다. 다시 검색해 보자.';
  }
}

form.addEventListener('submit', event => {
  event.preventDefault();
  const url = new URL(form.action);
  url.searchParams.set('q', field.value.trim());
  if (period.value) url.searchParams.set('month', period.value);
  history.pushState(null, '', url);
  search();
});
window.addEventListener('popstate', search);
more.addEventListener('click', () => {
  const firstNew = shown;
  showBatch();
  results.children[firstNew]?.querySelector('a').focus();
});
search();
