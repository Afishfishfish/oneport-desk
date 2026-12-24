'use strict';
const $ = id => document.getElementById(id);
const token = location.hash.slice(1) || sessionStorage.getItem('token');
if (token) sessionStorage.setItem('token', token);
history.replaceState(null, '', '/');

const presets = [
  ['自定义', 'openai', '', ''],
  ['Strata', 'openai', 'http://127.0.0.1:47831/v1', 'strata'],
  ['Unsloth Studio', 'openai', 'http://127.0.0.1:8888/v1', 'unsloth'],
  ['Ollama', 'ollama_chat', 'http://127.0.0.1:11434', 'ollama'],
  ['LM Studio', 'openai', 'http://127.0.0.1:1234/v1', 'lm'],
  ['llama.cpp', 'openai', 'http://127.0.0.1:8080/v1', 'llama'],
  ['vLLM', 'openai', 'http://127.0.0.1:8000/v1', 'vllm']
];
let state = {items: []}, chosen = [], current = 0, seq = 0;

function el(tag, text, css) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  if (css) item.className = css;
  return item;
}
function btn(text, fn, css) {
  const button = el('button', text, css);
  button.onclick = fn;
  return button;
}
function show(id, text, css = '') {
  const box = $(id);
  box.hidden = !text;
  box.textContent = text;
  box.className = 'notice ' + css;
}
function error(e) {
  show('toast', e.message, 'bad');
  $('toast').scrollIntoView({block:'nearest'});
}
async function api(cmd, extra = {}) {
  let res;
  try {
    res = await fetch('/manage', {
      method:'POST',
      headers:{'X-Session': token, 'Content-Type':'application/json'},
      body:JSON.stringify({cmd,rev:state.rev,...extra})
    });
  } catch {
    throw Error('管理窗口已关闭，请重新双击 Manage.cmd。');
  }
  const data = await res.json();
  if (!res.ok) throw Error(data.error || '会话失效，请重新打开管理页。');
  return data;
}
function service() {
  const kind = $('proto').value === 'custom' ? $('prefix').value.trim() : $('proto').value;
  return {base:$('url').value.trim().replace(/\/+$/, ''), key:$('key').value.trim(),
    auth:$('auth').value, kind};
}
function reset() {
  seq++;
  chosen = [];
  $('search').value = '';
  show('msg', '');
  const custom = $('proto').value === 'custom';
  $('other').hidden = !custom;
  $('query').disabled = custom;
  const {base,kind} = service();
  $('path').textContent = custom ? '请手动填写模型 ID，前缀不含斜杠。'
    : base ? '将请求 ' + base + (kind === 'ollama_chat' ? '/api/tags' : '/models')
    : '按服务要求填写基础地址。若需要 /v1 请保留。';
  render();
}
function addrChanged() {
  $('key').value = '';
  $('key').disabled = false;
  $('auth').value = 'auto';
  reset();
}
function choose(i, override) {
  current = i;
  const [,proto,base] = override || presets[i];
  $('proto').value = ['openai','ollama_chat'].includes(proto) ? proto : 'custom';
  $('prefix').value = proto;
  $('url').value = base;
  [...$('presets').children].forEach((h,j) => h.classList.toggle('active', i === j));
  addrChanged();
}
function showRoute(it) {
  const card = el('div', undefined, 'item');
  const row = el('div', undefined, 'row');
  const where = el('div', undefined, 'row');
  row.append(el('strong', it.name), btn('改名', async () => {
    const name = prompt('输入新的客户端别名', it.name);
    if (name && name !== it.name) await mutate('rename', {index:it.index,name});
  }, 'mini push'), btn('移除', async () => {
    if (confirm('从网关移除 '+it.name+'？模型文件会保留。')) await mutate('remove', {index:it.index});
  }, 'mini red'));
  where.append(el('span', it.base, 'sub tiny'), btn('接入同一服务', () => {
    const i = presets.findIndex(t => t[2] === it.base && t[1] === it.kind);
    choose(Math.max(0,i), ['',it.kind,it.base]);
    $('query').scrollIntoView({block:'nearest'});
  }, 'mini'));
  card.append(row, el('code', it.kind+'/'+it.mid), where);
  $('services').append(card);
}
async function load() {
  state = await api('state');
  $('services').replaceChildren();
  $('num').textContent = state.items.length;
  $('undo').disabled = !state.undo;
  $('host').value = state.host;
  $('port').value = state.port;
  $('lan').textContent = 'http://'+state.host+':'+state.port+'/v1';
  state.items.forEach(showRoute);
}
async function mutate(cmd, extra = {}) {
  try {
    await api(cmd, extra);
    addrChanged();
    await load();
    show('toast', '已保存。请启动或重启 Start.cmd，再刷新客户端。', 'good');
    window.scrollTo(0,0);
  } catch (e) { error(e); }
}
function alias(s) {
  const head = presets[current][3];
  const v = s.trim().replace(/[^\w.\u3400-\u9fff-]+/g,'-').replace(/^-+|-+$/g,'');
  return v ? (head ? head+'-' : '') + v : '';
}
function visible(x) {
  return x.manual || x.mid.toLowerCase().includes($('search').value.toLowerCase());
}
function count() {
  const n = chosen.filter(x => x.on).length;
  const subset = chosen.filter(x => visible(x) && !x.exists);
  $('all').checked = subset.length>0 && subset.every(x => x.on);
  $('all').indeterminate = !$('all').checked && subset.some(x => x.on);
  $('save').textContent = n ? '添加所选模型 ('+n+')' : '添加所选模型';
  $('save').disabled = !n;
}
function render() {
  $('models').replaceChildren();
  $('picker').hidden = !chosen.length;
  $('empty').hidden = !!chosen.length;
  for (const x of chosen.filter(visible)) {
    const row = el('div', undefined, 'model');
    const check = el('input'), name = el('input');
    const model = x.manual ? el('input') : el('code',x.mid);
    check.type = 'checkbox';
    check.checked = x.on;
    check.disabled = x.exists;
    check.onchange = () => { x.on = check.checked; count(); };
    check.setAttribute('aria-label', '选择 '+x.mid);
    name.placeholder = '别名';
    name.value = x.name;
    name.disabled = x.exists;
    name.oninput = () => { x.name = name.value; x.fixed = true; };
    if (x.manual) {
      model.placeholder = '输入模型 ID';
      model.value = x.mid;
      model.oninput = () => { x.mid = model.value; if (!x.fixed) name.value = x.name = alias(x.mid); };
    }
    row.append(check, model, name);
    $('models').append(row);
  }
  count();
}
presets.forEach((p,i) => $('presets').append(btn(p[0], () => choose(i))));
$('url').oninput = addrChanged;
$('proto').onchange = addrChanged;
$('prefix').oninput = addrChanged;
$('auth').onchange = () => {
  $('key').value = '';
  $('key').disabled = $('auth').value === 'none';
  reset();
};
$('key').oninput = reset;
$('apply').onclick = () => {
  const host = $('host').value.trim();
  if (host !== '127.0.0.1' && !confirm('使用局域网地址会允许网络连接。请仅在可信网络中启用并限制防火墙来源。继续？')) return;
  mutate('listen', {host,port:Number($('port').value)});
};
$('undo').onclick = () => { if (confirm('撤销上一次保存的修改？')) mutate('undo'); };
$('fresh').onclick = () => { addrChanged(); load().catch(error); };
$('all').onchange = () => {
  chosen.filter(x => visible(x) && !x.exists).forEach(x => x.on = $('all').checked);
  render();
};
$('search').oninput = render;
$('manual').onclick = () => {
  seq++;
  $('search').value = '';
  show('msg','');
  chosen.unshift({mid:'',name:'',manual:true,on:true});
  render();
  $('models').scrollTop = 0;
  $('models').children[0].children[1].focus();
};
$('query').onclick = async () => {
  const i = ++seq;
  show('msg','正在读取后端模型列表…');
  const s = service();
  try {
    const r = await api('discover',s);
    if (i !== seq) return;
    chosen = chosen.filter(x => x.manual);
    $('search').value = '';
    for (const mid of r.ids) {
      const prev = state.items.find(t => t.kind===s.kind && t.mid===mid && t.base===s.base);
      chosen.push({mid,name:prev ? '已配置 · '+prev.name : alias(mid),exists:!!prev,on:false});
    }
    render();
    show('msg', r.ids.length ? '读取到 '+r.ids.length+' 个模型。勾选后检查客户端别名。' : '后端列表为空，可手动添加。');
  } catch (e) { if (i === seq) show('msg',e.message,'bad'); }
};
$('save').onclick = async () => {
  const items = chosen.filter(x => x.on).map(x => ({name:x.name,mid:x.mid}));
  if (!items.length) return;
  $('save').disabled = true;
  await mutate('add', {...service(),items});
  count();
};
choose(0);
load().catch(error);
