"""Configuration operations, independent of the browser and the LiteLLM process."""
import copy
import http.client
import ipaddress
import json
import re
from urllib.parse import urlsplit

from store import require, UserError

PRIVATE = [ipaddress.ip_network(net) for net in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')]


def listener(host, port):
    try:
        addr = ipaddress.IPv4Address(host)
    except ValueError:
        raise UserError('请填写本机的 IPv4 地址。') from None
    require(host == '127.0.0.1' or any(addr in net for net in PRIVATE),
            '仅支持 127.0.0.1 或指定的私有 IPv4 地址。')
    require(type(port) is int and 1024 <= port <= 65535, '请输入 1024 到 65535 的端口。')


def endpoint(base, cfg):
    require(base and base.isascii() and len(base) < 2048 and not re.search(r'[\s\\?#@]', base),
            '请输入完整的 API 地址，不含空格、账户或查询参数。')
    try:
        u = urlsplit(base)
        port = u.port
    except ValueError:
        raise UserError('请检查地址与端口。') from None
    require(u.hostname and u.scheme in ('https', 'http') and port != 0, '地址需要包含 http:// 或 https://。')
    local = {'localhost', '::1', '127.0.0.1', '0.0.0.0', cfg['host']}
    require(not (u.hostname in local and port == cfg['port']), '此地址会指向网关自身，请改用后端地址。')
    require(not u.path.endswith(('/chat/completions','/models','/api/tags','/api/chat','/responses')),
            '请填 API 基础地址，去掉末尾的请求路径。')
    return u


def discover(u, kind, key):
    require(kind in ('openai','ollama_chat'), '自定义前缀请手动添加。')
    ollama = kind == 'ollama_chat'
    path = u.path.rstrip('/') + ('/api/tags' if ollama else '/models')
    cls = http.client.HTTPSConnection if u.scheme == 'https' else http.client.HTTPConnection
    conn = cls(u.hostname, u.port, timeout=12)
    try:
        headers = {'Accept':'application/json'}
        if key:
            headers['Authorization'] = 'Bearer ' + key
        # Make exactly one request to the chosen host. Don't forward keys on redirects.
        conn.request('GET', path, headers=headers)
        r = conn.getresponse()
        require(r.status not in (401,403), '服务拒绝访问，请核对后端密钥。')
        require(r.status != 404, '找不到模型列表。请核对 /v1 或手动添加。')
        require(r.status == 200, '服务返回 HTTP %d。请检查 API 地址。' % r.status)
        limit = 4 * 1024 * 1024
        raw = r.read(limit + 1)
        require(len(raw) <= limit, '模型列表过大，请手动添加。')
        obj = json.loads(raw)
        rows = obj.get('models' if ollama else 'data')
        require(isinstance(rows, list), '未识别模型列表结构，请手动添加。')
        ids = [(x.get('name') or x.get('model')) if ollama else x.get('id')
               for x in rows if isinstance(x, dict)]
        return list(dict.fromkeys(x for x in ids if isinstance(x,str) and x and x.isprintable() and len(x)<512))
    except (ValueError, AttributeError):
        raise UserError('服务未返回预期 JSON，请检查 API 地址。') from None
    except (OSError, http.client.HTTPException):
        raise UserError('连接失败。请核对服务状态、端口及证书。') from None
    finally:
        conn.close()


def service(d, state):
    cfg = state['config']
    base = d['base'].strip().rstrip('/')
    kind = d['kind']
    u = endpoint(base, cfg)
    require(re.fullmatch('[A-Za-z0-9_-]{1,64}', kind), '请指定正确的提供商前缀。')
    if kind == 'ollama_chat':
        require(not u.path.endswith(('/v1','/api')), 'Ollama 原生协议请去掉 /v1 或 /api。')
    key = d.get('key','').strip()
    if d.get('auth') == 'none':
        key = ''
    elif not key:
        require(d.get('auth') != 'new', '请填写新密钥。')
        options = {x['key'] for x in cfg['routes'] if x['base']==base and x['kind']==kind}
        require(len(options)<=1, '此服务有多个密钥，请明确选择免密或输入密钥。')
        key = next(iter(options),'')
    require(not key or (key.isascii() and key.isprintable() and ' ' not in key),
            '请只填写后端密钥，不加 Bearer。')
    require(key != state['master'], '不能将网关管理员密钥作为后端密钥。')
    return base, u, kind, key


def alias(name, rows):
    name = name.strip()
    require(name and name.isprintable() and len(name)<=160 and '*' not in name
            and not name.startswith('os.environ'), '请输入有效别名，不能使用通配符。')
    require(all(x['name']!=name for x in rows), '这个别名已经存在。')
    return name


def action(store, d):
    obj = store.read()
    cfg = obj['config']
    rows = cfg['routes']
    cmd = d['cmd']
    if cmd == 'state':
        public = [dict(index=i, **{k:r[k] for k in ('name','base','kind','mid')})
                  for i,r in enumerate(rows)]
        return dict(items=public, rev=obj['revision'], undo=obj['previous'] is not None,
                    host=cfg['host'], port=cfg['port'])
    require(d.get('rev')==obj['revision'], '配置已由其他窗口修改，请刷新。')
    previous = copy.deepcopy(cfg)
    if cmd == 'undo':
        require(obj['previous'] is not None, '没有可撤销的操作。')
        obj['config'] = obj['previous']
        previous = None
    elif cmd == 'listen':
        host, port = d['host'].strip(), d['port']
        listener(host, port)
        cfg.update(host=host, port=port)
        for r in rows:
            endpoint(r['base'], cfg)
    elif cmd in ('remove','rename'):
        i = d['index']
        require(type(i) is int and 0<=i<len(rows), '未找到该模型。')
        if cmd == 'remove':
            rows.pop(i)
        else:
            rows[i]['name'] = alias(d['name'], rows[:i]+rows[i+1:])
    elif cmd in ('discover','add'):
        base, u, kind, key = service(d, obj)
        if cmd == 'discover':
            return dict(ids=discover(u, kind, key))
        chosen = d['items']
        require(0 < len(chosen) <= 500, '每次可选 1 至 500 个模型。')
        seen = {(r['base'],r['kind'],r['mid']) for r in rows}
        for item in chosen:
            mid = item['mid'].strip()
            require(mid and mid.isprintable() and len(mid)<512 and '*' not in mid, '请输入准确的模型 ID。')
            require((base,kind,mid) not in seen, '该服务中的模型已配置，请检查是否重复选择。')
            seen.add((base,kind,mid))
            rows.append(dict(name=alias(item['name'],rows), base=base,
                             kind=kind, mid=mid, key=key))
    else:
        raise UserError('操作类型未识别。')
    obj['previous'] = previous
    obj['revision'] += 1
    store.write(obj)
    return dict(ok=True)


def runtime(state):
    """Generate only supported LiteLLM fields. Keys stay outside the YAML."""
    cfg = state['config']
    listener(cfg['host'],cfg['port'])
    require(cfg['routes'], '请先双击 Manage.cmd 添加至少一个模型。')
    variables = {'LITELLM_MASTER_KEY':state['master']}
    routes = []
    for i,r in enumerate(cfg['routes']):
        endpoint(r['base'],cfg)
        p = dict(model=r['kind']+'/'+r['mid'], api_base=r['base'])
        if r['key']:
            var = 'ONEPORT_KEY_%d' % i
            variables[var] = r['key']
            p['api_key'] = 'os.environ/'+var
        elif r['kind']=='openai':
            p['api_key'] = 'not-needed'
        routes.append(dict(model_name=r['name'],litellm_params=p))
    return dict(model_list=routes, litellm_settings=dict(drop_params=True),
                general_settings=dict(master_key='os.environ/LITELLM_MASTER_KEY',
                                      trusted_proxy_ranges=[])), variables
