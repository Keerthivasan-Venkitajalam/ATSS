// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
// The search field on the Files page. The list of files is loaded when the field is used.
(() => {
  const box = document.querySelector('.finder'), field = box.querySelector('input'), found = document.querySelector('#found'), folder = document.querySelector('#folder');
  let list;
  const load = () => { if (list) return; list = []; const s = document.createElement('script'); s.src = 'list.js'; s.onload = () => { list = window.FILES; show(); }; document.head.append(s); };
  const show = () => {
    const words = field.value.toLowerCase().split(/\s+/).filter(Boolean);
    folder.hidden = words.length > 0;
    const hits = words.length ? list.filter(([path]) => words.every(w => path.toLowerCase().includes(w))) : [];
    found.querySelector('p').textContent = words.length ? hits.length + (hits.length === 1 ? ' file' : ' files') + (hits.length > 100 ? ', the first 100 are shown' : '') : '';
    found.querySelector('ul').replaceChildren(...hits.slice(0, 100).map(([path, size, href]) => {
      const row = document.createElement('li'), a = document.createElement('a'), name = document.createElement('span'), much = document.createElement('span');
      a.href = href; name.textContent = path; much.textContent = size; a.append(name, much); row.append(a); return row;
    }));
  };
  box.hidden = false;
  field.addEventListener('focus', load);
  field.addEventListener('input', () => { load(); show(); });
})();
