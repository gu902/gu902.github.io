{
  // 초성 검색: "ㅂㅈㅂㅌㄹ" -> 보조배터리
  const CHO = ['ㄱ','ㄲ','ㄴ','ㄷ','ㄸ','ㄹ','ㅁ','ㅂ','ㅃ','ㅅ','ㅆ','ㅇ','ㅈ','ㅉ','ㅊ','ㅋ','ㅌ','ㅍ','ㅎ'];
  const cho = s => [...s].map(ch => {
    const c = ch.charCodeAt(0) - 0xAC00;
    return c >= 0 && c < 11172 ? CHO[Math.floor(c / 588)] : ch;
  }).join('');
  const norm = s => (s || '').toLowerCase().replace(/[\s·()\-_/]/g, '');
  const isCho = s => /^[ㄱ-ㅎ]+$/.test(s);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const DATA = (window.SEARCH_INDEX || []).map(d => {
    const names = [d.t, ...(d.a || [])];
    return { ...d, keys: names.map(norm), chos: names.map(n => norm(cho(n))) };
  });

  function find(q) {
    const n = norm(q);
    if (!n) return [];
    const scored = [];
    for (const d of DATA) {
      let score = 0;
      d.keys.forEach((k, i) => {
        if (k === n) score = Math.max(score, i === 0 ? 100 : 90);
        else if (k.startsWith(n)) score = Math.max(score, i === 0 ? 80 : 70);
        else if (k.includes(n)) score = Math.max(score, i === 0 ? 60 : 50);
        else if (n.length > 1 && n.includes(k) && k.length > 1) score = Math.max(score, 40);
      });
      if (!score && isCho(n)) d.chos.forEach(k => { if (k.includes(n)) score = Math.max(score, k.startsWith(n) ? 45 : 35); });
      if (score) scored.push([score + Math.min(d.p || 0, 3000) / 1000, d]);
    }
    return scored.sort((a, b) => b[0] - a[0]).slice(0, 8).map(x => x[1]);
  }

  for (const form of document.querySelectorAll('form.search')) {
    const pre = form.dataset.pre || '';
    const input = form.querySelector('input');
    const list = form.querySelector('.results');
    let hits = [], on = -1;

    const render = () => {
      const q = input.value.trim();
      hits = find(q);
      on = hits.length ? 0 : -1;
      if (!q) { list.hidden = true; list.innerHTML = ''; return; }
      list.innerHTML = hits.length
        ? hits.map((d, i) => `<li><a href="${pre}items/${encodeURIComponent(d.s)}.html" class="${i === on ? 'on' : ''}"><span>${esc(d.t)}</span><small>${esc((d.m || []).join(' · '))}</small></a></li>`).join('')
        : `<li><span class="none">"${esc(q)}"은(는) 아직 사전에 없어요. 비슷한 이름으로 찾아보거나, <a class="ask" href="${pre}qa.html">묻고 답하기</a>에 질문을 남겨 주세요.</span></li>`;
      list.hidden = false;
    };
    const mark = () => list.querySelectorAll('a').forEach((a, i) => a.classList.toggle('on', i === on));

    input.addEventListener('input', render);
    input.addEventListener('focus', () => { if (input.value.trim()) render(); });
    input.addEventListener('keydown', ev => {
      if (ev.key === 'ArrowDown' && hits.length) { ev.preventDefault(); on = (on + 1) % hits.length; mark(); }
      else if (ev.key === 'ArrowUp' && hits.length) { ev.preventDefault(); on = (on - 1 + hits.length) % hits.length; mark(); }
      else if (ev.key === 'Escape') { list.hidden = true; }
    });
    form.addEventListener('submit', ev => {
      ev.preventDefault();
      render();
      if (hits[on >= 0 ? on : 0]) location.href = `${pre}items/${encodeURIComponent(hits[on >= 0 ? on : 0].s)}.html`;
    });
    document.addEventListener('click', ev => { if (!form.contains(ev.target)) list.hidden = true; });
  }

  // 좁은 화면 표: 칸 이름 붙이기
  for (const t of document.querySelectorAll('table.stack')) {
    const heads = [...t.querySelectorAll('thead th')].map(th => th.textContent);
    t.querySelectorAll('tbody tr').forEach(tr => [...tr.cells].forEach((td, i) => { td.dataset.l = heads[i] || ''; }));
  }
}
