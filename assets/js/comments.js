const comments = document.querySelector('[data-disqus]');

comments.addEventListener('toggle', function loadComments() {
  if (!comments.open) return;
  comments.removeEventListener('toggle', loadComments);
  const script = document.createElement('script');
  script.src = 'https://' + comments.dataset.disqus + '.disqus.com/embed.js';
  script.async = true;
  document.head.append(script);
});
