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

  // 검색 결과 주소: 버리는 법은 items/, 줄이는 법은 reduce/
  const href = d => /^(items|reduce)\/[a-z0-9-]+\.html$/.test(d.u || '') ? d.u : `items/${encodeURIComponent(d.s)}.html`;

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
        ? hits.map((d, i) => `<li><a href="${pre}${href(d)}" class="${i === on ? 'on' : ''}"><span>${esc(d.t)}</span><small>${esc([d.k, ...(d.m || [])].filter(Boolean).join(' · '))}</small></a></li>`).join('')
        : `<li><span class="none">"${esc(q)}"은(는) 아직 없어요. 비슷한 이름으로 찾아보거나, <a class="ask" href="${pre}qa.html">묻고 답하기</a>에 질문을 남겨 주세요.</span></li>`;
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
      if (hits[on >= 0 ? on : 0]) location.href = pre + href(hits[on >= 0 ? on : 0]);
    });
    document.addEventListener('click', ev => { if (!form.contains(ev.target)) list.hidden = true; });
  }

  // 좁은 화면 표: 칸 이름 붙이기
  for (const t of document.querySelectorAll('table.stack')) {
    const heads = [...t.querySelectorAll('thead th')].map(th => th.textContent);
    t.querySelectorAll('tbody tr').forEach(tr => [...tr.cells].forEach((td, i) => { td.dataset.l = heads[i] || ''; }));
  }
}

// 우리 동네 대형폐기물 신고하는 곳: 시·도 → 시·군·구 고르기
{
  const DATA = window.BULKY_DATA || [];
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const safe = u => /^https?:\/\/[^\s"'<>]+$/.test(u || '') ? u : '';
  for (const box of document.querySelectorAll('.bulky-pick')) {
    const pre = box.dataset.pre || '';
    const sido = box.querySelector('.b-sido'), gu = box.querySelector('.b-gu');
    const out = box.parentElement.querySelector('.bulky-out');
    const page = s => s === 'busan' ? `${pre}guides/busan-bulky.html` : `${pre}guides/bulky/${encodeURIComponent(s)}.html`;
    sido.addEventListener('change', () => {
      const sd = DATA.find(x => x.s === sido.value);
      gu.innerHTML = '<option value="">시·군·구 고르기</option>' + (sd ? sd.d.map((d, i) => `<option value="${i}">${esc(d.n)}</option>`).join('') : '');
      gu.disabled = !sd; out.innerHTML = '';
    });
    gu.addEventListener('change', () => {
      const sd = DATA.find(x => x.s === sido.value);
      const d = sd && sd.d[+gu.value];
      if (!d || gu.value === '') { out.innerHTML = ''; return; }
      const link = safe(d.l);
      out.innerHTML = d.o
        ? `<div class="bulky-res"><strong>${esc(sd.n)} ${esc(d.n)}</strong><span>${esc(d.h)}</span>${link ? `<a class="btn" href="${esc(link)}" rel="noopener" target="_blank">신고하러 가기</a>` : ''}<a class="small" href="${page(sd.s)}">${esc(sd.n)} 전체 목록</a></div>`
        : `<div class="bulky-res"><strong>${esc(sd.n)} ${esc(d.n)}</strong><span>아직 확인 중입니다. ${esc(d.n)} 누리집에서 "대형폐기물"을 찾거나 읍·면·동 행정복지센터에 물어보세요.</span><a class="small" href="${page(sd.s)}">${esc(sd.n)} 전체 목록</a></div>`;
    });
  }
}
