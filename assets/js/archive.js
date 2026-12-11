const archive = document.querySelector('#archive-search');
const form = archive.querySelector('form');
const field = archive.querySelector('input');
const status = archive.querySelector('[role="status"]');
const results = document.querySelector('#search-results');
const recent = document.querySelector('#archive-recent');
const more = document.querySelector('#search-more');
const batchSize = 24;
let index;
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
  const params = new URLSearchParams(location.search);
  const query = params.get('q') || '';
  const tag = params.get('tag') || '';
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
    index ||= fetch(archive.dataset.index).then(response => {
      if (!response.ok) throw new Error('Search index unavailable');
      return response.json();
    }).catch(error => {
      index = undefined;
      throw error;
    });
    const posts = await index;
    if (request !== revision) return;
    matches = posts.filter(post => {
      const tags = (post.tags || []).map(normalize);
      const searchable = normalize(post.title + ' ' + tags.join(' '));
      return (!tag || tags.includes(normalize(tag))) &&
        terms.every(term => searchable.includes(term));
    });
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
