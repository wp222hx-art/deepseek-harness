/* gdx console — frontend.
 *
 * No framework, no build step. The rules this file follows:
 *
 * 1. Nothing is rendered as innerHTML from server data. Every value goes
 *    through a text node. A review body containing markup is data, not code.
 *
 * 2. A result is never rendered without its limits. `renderEvidence` reads the
 *    envelope and refuses to draw the value if `limits` is missing — a loud
 *    failure here is correct, because a silently unqualified number is exactly
 *    the artefact this whole project is built to prevent.
 *
 * 3. The gap notice renders for every role, executable or not. Roles that work
 *    still have limits, and hiding them for the working ones would teach the
 *    reader that "no warning" means "no caveats".
 */

'use strict';

const $ = (id) => document.getElementById(id);

function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined && text !== null) n.textContent = String(text);
  return n;
}

async function api(path, body) {
  const opts = body
    ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
    : {};
  const res = await fetch(path, opts);
  let data;
  try {
    data = await res.json();
  } catch {
    throw { kind: 'internal', error: `HTTP ${res.status}：响应不是 JSON` };
  }
  if (!res.ok) throw data;
  return data;
}

const EXAMPLES = [
  '这个品类的市场规模有多大？',
  '最近差评变多了，玩家在抱怨什么？',
  '应该优先做哪几个语种的本地化？',
  '竞品的画风和配色怎么对比',
  'CPI 1.2 的投放还划算吗',
  '上主机需要过哪些认证',
  '帧率在低配机上掉得厉害',
];

// ── number formatting ───────────────────────────────────────────────────

function fmt(v) {
  if (v === null || v === undefined) return '—';
  if (typeof v === 'boolean') return v ? '是' : '否';
  if (typeof v === 'number') {
    if (Number.isInteger(v)) return v.toLocaleString('en-US');
    if (Math.abs(v) < 1) return v.toFixed(4);
    return v.toFixed(2);
  }
  if (Array.isArray(v)) return v.length ? v.join('、') : '—';
  if (typeof v === 'object') return JSON.stringify(v);
  return String(v);
}

const LABELS = {
  appid: 'AppID', name: '名称', total_reviews: '总评论数', total_positive: '好评数',
  total_negative: '差评数', review_score_desc: '评价', positive_share: '好评率',
  review_score: '评分档', release_date: '发行日', coming_soon: '未发售',
  developers: '开发商', publishers: '发行商', genres: '类型', categories: '分类',
  price_final_cents: '价格(分)', price_currency: '货币', discount_percent: '折扣%',
  metacritic: 'Metacritic', controller_support: '手柄支持', is_free: '免费',
  type: '类型', platforms: '平台', supported_languages: '支持语言',
  revenue_per_install: '每安装收入', payback_ratio: '回本倍数',
  payback_spread: '区间宽度', verdict: '判定',
  language: '语种', count: '计数', share: '占比', share_95ci: '95% 置信区间',
  theme: '主题', distinct_authors: '去重作者数', themes: '主题命中',
  pool_size: '语料池大小', filters: '过滤器', positive: '好评数', total: '总数',
  low: '下界', high: '上界', n: '样本数',
  p10_hours: 'P10 时长(h)', median_hours: '中位时长(h)', p90_hours: 'P90 时长(h)',
  under_1h_share: '<1h 占比', under_2h_share: '<2h 占比',
  playtime: '游玩时长分布',
};
const label = (k) => LABELS[k] || k;

// ── evidence rendering ──────────────────────────────────────────────────

/** Render one Evidence envelope. Refuses to draw a value with no limits. */
function renderEvidence(ev, title) {
  const box = el('div', 'result');

  if (!ev || typeof ev !== 'object' || !Array.isArray(ev.limits) || ev.limits.length === 0) {
    box.className = 'result error';
    box.appendChild(el('div', 'err-msg',
      '拒绝渲染：该结果缺少 limits 字段。没有限制说明的数字不会显示在这个界面上。'));
    return box;
  }

  const head = el('div', 'res-head');
  head.appendChild(el('span', `tier ${ev.tier}`, `TIER ${ev.tier}`));
  if (title) head.appendChild(el('span', 'src', title));
  head.appendChild(el('span', 'src', ev.source));
  const meta = el('span', 'meta',
    (ev.n !== null && ev.n !== undefined ? `n=${Number(ev.n).toLocaleString('en-US')} · ` : '') +
    (ev.retrieved_at || ''));
  head.appendChild(meta);
  box.appendChild(head);

  box.appendChild(renderValue(ev.value));

  // Limits. Always. At full length.
  const lim = el('div', 'limits');
  lim.appendChild(el('b', null, `限制条件（${ev.limits.length} 条，全部显示）`));
  const ul = el('ul');
  for (const l of ev.limits) {
    const li = el('li');
    // Upper-case runs in the source text are deliberate emphasis from the
    // toolkit authors; preserve it as emphasis rather than shouting.
    const parts = String(l).split(/([A-Z][A-Z \u2014,-]{5,})/);
    parts.forEach((p, i) => {
      if (i % 2 === 1) li.appendChild(el('strong', null, p));
      else li.appendChild(document.createTextNode(p));
    });
    ul.appendChild(li);
  }
  lim.appendChild(ul);
  box.appendChild(lim);

  box.appendChild(el('div', 'method', `method: ${ev.method}`));
  return box;
}

function renderValue(value) {
  const body = el('div', 'res-body');

  if (Array.isArray(value)) {
    body.appendChild(renderTable(value));
    return body;
  }
  if (value && typeof value === 'object') {
    // A dict may carry nested row-lists (themes) alongside scalars (pool_size).
    // Render each in the form that fits it, rather than guessing a single one.
    const scalars = [];
    const tables = [];
    for (const [k, v] of Object.entries(value)) {
      if (Array.isArray(v) && v.length && typeof v[0] === 'object') tables.push([k, v]);
      else scalars.push([k, v]);
    }
    if (scalars.length) {
      const dl = el('dl', 'kv');
      for (const [k, v] of scalars) {
        dl.appendChild(el('dt', null, label(k)));
        dl.appendChild(el('dd', typeof v === 'number' ? 'num' : null, fmt(v)));
      }
      body.appendChild(dl);
    }
    for (const [k, rows] of tables) {
      if (scalars.length || tables.length > 1) {
        const cap = el('div', 'cmd-returns', label(k));
        cap.style.marginTop = '10px';
        body.appendChild(cap);
      }
      body.appendChild(renderTable(rows));
    }
    return body;
  }

  body.appendChild(el('div', 'kv', fmt(value)));
  return body;
}

/* Bars are drawn ONLY for a column literally named `share`, because that is
 * the only case where the toolkit has told us the number is a proportion of a
 * common whole. An earlier version inferred "looks like a distribution" from
 * a dict of numbers and would have drawn playtime percentiles as comparable
 * bars — implying a comparability that does not exist. Inferring meaning from
 * the shape of a number is the exact error this project is built to refuse. */
function renderTable(rows) {
  if (!rows.length) return el('div', null, '（空）');
  if (typeof rows[0] !== 'object') {
    return el('div', null, rows.map(fmt).join('、'));
  }
  const cols = Object.keys(rows[0]).filter((c) =>
    rows.some((r) => r[c] !== null && r[c] !== undefined && r[c] !== ''));

  const hasShare = cols.includes('share');
  const maxShare = hasShare
    ? Math.max(...rows.map((r) => Number(r.share) || 0), 0) : 0;

  const t = el('table', 'grid');
  const hr = el('tr');
  cols.forEach((c) => hr.appendChild(el('th', null, label(c))));
  if (hasShare && maxShare > 0) hr.appendChild(el('th', null, ''));
  t.appendChild(hr);

  for (const row of rows) {
    const tr = el('tr');
    cols.forEach((c) => {
      const v = row[c];
      const txt = c === 'share' && typeof v === 'number'
        ? (v * 100).toFixed(1) + '%' : fmt(v);
      tr.appendChild(el('td', typeof v === 'number' ? 'num' : null, txt));
    });
    if (hasShare && maxShare > 0) {
      const bc = el('td');
      bc.style.width = '110px';
      const bar = el('div', 'bar');
      bar.style.width = Math.max(1, ((Number(row.share) || 0) / maxShare) * 100) + '%';
      bc.appendChild(bar);
      tr.appendChild(bc);
    }
    t.appendChild(tr);
  }
  return t;
}

function renderError(e) {
  const box = el('div', 'result error');
  const head = el('div', 'res-head');
  const kinds = { bad_request: '参数错误', upstream: '上游失败', internal: '内部错误' };
  head.appendChild(el('span', 'err-kind', kinds[e && e.kind] || '错误'));
  box.appendChild(head);
  box.appendChild(el('div', 'err-msg', (e && e.error) || String(e)));
  return box;
}

// ── command runner ──────────────────────────────────────────────────────

function renderCommand(cmd) {
  const wrap = el('div', 'cmd');

  const title = el('div', 'cmd-title');
  title.appendChild(el('span', 'cname', cmd.name));
  title.appendChild(el('span', 'clabel', cmd.label));
  wrap.appendChild(title);
  wrap.appendChild(el('div', 'cmd-returns', '返回：' + cmd.returns));

  const form = el('div', 'params');
  const inputs = {};

  for (const p of cmd.params) {
    const f = el('div', 'field' + (p.kind === 'text' && p.key !== 'appids' ? '' : ' wide'));
    f.appendChild(el('label', null, p.label + (p.required ? ' *' : '')));

    let input;
    if (p.kind === 'enum') {
      input = el('select');
      for (const c of p.choices) {
        const o = el('option', null, c);
        o.value = c;
        if (c === p.default) o.selected = true;
        input.appendChild(o);
      }
    } else if (p.kind === 'bool') {
      input = el('select');
      [['false', '否（排除）'], ['true', '是（包含）']].forEach(([v, t]) => {
        const o = el('option', null, t);
        o.value = v;
        if ((v === 'true') === Boolean(p.default)) o.selected = true;
        input.appendChild(o);
      });
    } else {
      input = el('input');
      input.type = p.kind === 'int' ? 'number' : 'text';
      if (p.default !== null && p.default !== undefined) input.value = p.default;
      if (p.key === 'appid') input.placeholder = '620';
    }
    f.appendChild(input);
    if (p.help) f.appendChild(el('div', 'hint', p.help));
    inputs[p.key] = { input, kind: p.kind };
    form.appendChild(f);
  }

  const runField = el('div', 'field');
  const btn = el('button', null, '执行');
  runField.appendChild(btn);
  form.appendChild(runField);
  wrap.appendChild(form);

  const out = el('div');
  wrap.appendChild(out);

  btn.addEventListener('click', async () => {
    const params = {};
    for (const [k, { input, kind }] of Object.entries(inputs)) {
      let v = input.value;
      if (kind === 'bool') v = v === 'true';
      params[k] = v;
    }
    out.textContent = '';
    btn.disabled = true;
    const spin = el('div', 'spinner', '请求中…（Steam 接口限速 1.5 秒/次，抓取评论可能需要数十秒）');
    out.appendChild(spin);

    try {
      const data = await api('/api/run', { command: cmd.name, params });
      out.textContent = '';
      const r = data.result;
      // A command may return one envelope or several named ones.
      if (r && typeof r === 'object' && !Array.isArray(r) && !('limits' in r)) {
        for (const [k, sub] of Object.entries(r)) {
          if (sub && typeof sub === 'object' && Array.isArray(sub.limits)) {
            out.appendChild(renderEvidence(sub, label(k)));
          }
        }
        // `ua` returns plain interval strings, already self-describing.
        if (!out.children.length) out.appendChild(renderPlain(r, cmd));
      } else {
        out.appendChild(renderEvidence(r, null));
      }
    } catch (e) {
      out.textContent = '';
      out.appendChild(renderError(e));
    } finally {
      btn.disabled = false;
    }
  });

  return wrap;
}

/** For `ua`, whose output is intervals rather than an Evidence envelope. */
function renderPlain(obj, cmd) {
  const box = el('div', 'result');
  const head = el('div', 'res-head');
  head.appendChild(el('span', 'tier C', 'TIER = 输入'));
  head.appendChild(el('span', 'src', cmd.label));
  box.appendChild(head);
  box.appendChild(renderValue(obj));
  const lim = el('div', 'limits');
  lim.appendChild(el('b', null, '限制条件（全部显示）'));
  const ul = el('ul');
  [
    '输出是区间，不是点估计。区间的可信度不会高于你输入的假设——这里没有任何外部数据。',
    '结论的 tier 等于输入中最弱的那一项。若 CPI 与 ARPPU 来自不同口径的面板，不要合并解读。',
    '回本倍数跨越 1 时表示「未定」，不表示「持平」。',
  ].forEach((t) => ul.appendChild(el('li', null, t)));
  lim.appendChild(ul);
  box.appendChild(lim);
  return box;
}

// ── candidates ──────────────────────────────────────────────────────────

function renderCandidate(c, rank) {
  const r = c.route;
  const box = el('div', 'cand ' + (rank === 0 ? 'primary' : '') + (r.executable ? '' : ' blocked'));

  const head = el('div', 'cand-head');
  head.appendChild(el('span', 'rank', rank === 0 ? '首选' : '备选 ' + rank));
  head.appendChild(el('span', 'name', r.name));
  head.appendChild(el('span', 'rid', r.role_id));
  head.appendChild(el('span', 'score', `命中 ${c.score} · Tier ${r.tiers.join('/')}`));
  box.appendChild(head);

  box.appendChild(el('p', 'owns', '负责：' + r.owns));

  if (c.matched && c.matched.length) {
    const m = el('div', 'matched');
    m.appendChild(document.createTextNode('匹配词：'));
    c.matched.forEach((t) => m.appendChild(el('code', null, t)));
    box.appendChild(m);
  }

  // The gap shows for every role, working or not.
  if (r.gap) {
    const g = el('div', 'gap');
    g.appendChild(el('b', null, r.executable ? '这个角色取不到什么' : '当前无法执行 · 原因'));
    g.appendChild(document.createTextNode(r.gap));
    box.appendChild(g);
  }

  if (r.commands && r.commands.length) {
    const c2 = el('div', 'cmds');
    c2.appendChild(el('b', null, `可执行命令（${r.commands.length}）`));
    r.commands.forEach((cmd) => c2.appendChild(renderCommand(cmd)));
    box.appendChild(c2);
  }

  return box;
}

async function dispatch(push = true) {
  const q = $('q').value.trim();
  // Deep link, so a dispatch can be shared or reloaded. Provenance applies to
  // the question too: a colleague should be able to see exactly what was asked.
  if (push) {
    const u = new URL(location.href);
    if (q) u.searchParams.set('q', q); else u.searchParams.delete('q');
    history.replaceState(null, '', u);
  }
  const host = $('cands');
  host.textContent = '';
  if (!q) {
    host.appendChild(el('div', 'empty', '请输入问题。'));
    $('route-note').textContent = '';
    return;
  }
  host.appendChild(el('div', 'spinner', '调度中…'));

  try {
    const data = await api('/api/route', { question: q, limit: 3 });
    host.textContent = '';
    if (!data.candidates.length) {
      host.appendChild(el('div', 'empty',
        '没有角色匹配这个问题。这比随便指派一个角色更诚实——请换个说法，或查看下方的全部角色列表。'));
      $('route-note').textContent = '0 个候选';
      return;
    }
    data.candidates.forEach((c, i) => host.appendChild(renderCandidate(c, i)));
    $('route-note').textContent = data.candidates.length > 1
      ? `${data.candidates.length} 个候选 · 存在歧义，备选一并列出`
      : '1 个候选';
  } catch (e) {
    host.textContent = '';
    host.appendChild(renderError(e));
  }
}

// ── roster ──────────────────────────────────────────────────────────────

async function loadRoster() {
  try {
    const { roles } = await api('/api/roles');
    const host = $('roster');
    host.textContent = '';
    let on = 0;
    for (const r of roles) {
      if (r.executable) on++;
      const card = el('div', 'rc');
      const h = el('div', 'rc-head');
      h.appendChild(el('span', 'n', r.name));
      h.appendChild(el('span', 'd', r.domain));
      h.appendChild(el('span', 'st ' + (r.executable ? 'on' : 'off'),
        r.executable ? `${r.commands.length} 个命令可跑` : '暂无可执行数据源'));
      card.appendChild(h);
      card.appendChild(el('div', 'o', r.owns));
      card.appendChild(el('div', 'sk', r.skills.join(' · ')));
      host.appendChild(card);
    }
    $('roster-note').textContent =
      `${roles.length} 个角色 · ${on} 个当前可取证据 · ${roles.length - on} 个需要你方数据`;
  } catch (e) {
    $('roster').appendChild(renderError(e));
  }
}

async function loadHealth() {
  try {
    const h = await api('/api/health');
    $('health').textContent = h.ok
      ? `自检通过 · ${h.roles} 个角色 · 命令：${h.commands.join(', ')}`
      : '';
    if (!h.ok) {
      const s = el('span', 'bad', '自检失败：' + h.problems.join('；'));
      $('health').textContent = '';
      $('health').appendChild(s);
    }
  } catch {
    $('health').textContent = '自检请求失败';
  }
}

function initExamples() {
  const host = $('examples');
  EXAMPLES.forEach((t) => {
    const s = el('span', null, t);
    s.addEventListener('click', () => { $('q').value = t; dispatch(); });
    host.appendChild(s);
  });
}

$('go').addEventListener('click', dispatch);
$('q').addEventListener('keydown', (e) => { if (e.key === 'Enter') dispatch(); });

initExamples();
loadHealth();
loadRoster();

const preset = new URLSearchParams(location.search).get('q');
if (preset) { $('q').value = preset; dispatch(false); }
