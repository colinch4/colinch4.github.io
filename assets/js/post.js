(() => {
  const content = document.querySelector('.post-content');
  if (!content) return;

  // 1. Auto Table of Contents (when >= 2 h2/h3 headings)
  const toc = document.querySelector('.post-toc');
  const headings = Array.from(content.querySelectorAll('h2, h3')).filter(
    h => h.textContent.trim().length > 0
  );
  if (toc && headings.length >= 2) {
    const usedIds = new Set(Array.from(document.querySelectorAll('[id]'), el => el.id));
    const list = document.createElement('ol');
    for (const h of headings) {
      if (!h.id) {
        let base = h.textContent
          .trim()
          .toLowerCase()
          .replace(/[^\w가-힣\s-]/g, '')
          .replace(/\s+/g, '-') || 'section';
        let id = base;
        let n = 2;
        while (usedIds.has(id)) id = `${base}-${n++}`;
        h.id = id;
        usedIds.add(id);
      }
      const li = document.createElement('li');
      if (h.tagName === 'H3') li.className = 'toc-sub';
      const a = document.createElement('a');
      a.href = `#${h.id}`;
      a.textContent = h.textContent.trim();
      li.appendChild(a);
      list.appendChild(li);
    }

    const details = document.createElement('details');
    details.open = headings.length <= 8;
    const summary = document.createElement('summary');
    summary.textContent = `목차 (${headings.length})`;
    details.append(summary, list);
    toc.appendChild(details);
    toc.hidden = false;
  }

  // 2. One-click copy button on every code block
  const blocks = content.querySelectorAll('pre');
  for (const pre of blocks) {
    const code = pre.querySelector('code') || pre;
    if (!code.textContent.trim()) continue;
    const wrap = document.createElement('div');
    wrap.className = 'code-block';
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(pre);

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'copy-btn';
    btn.textContent = '복사';
    btn.setAttribute('aria-label', '코드 복사');
    btn.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(code.textContent);
        btn.textContent = '복사됨';
        btn.dataset.copied = 'true';
        setTimeout(() => {
          btn.textContent = '복사';
          delete btn.dataset.copied;
        }, 1600);
      } catch {
        btn.textContent = '실패';
        setTimeout(() => { btn.textContent = '복사'; }, 1600);
      }
    });
    wrap.appendChild(btn);
  }
})();
