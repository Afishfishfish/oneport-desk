"""Desktop entry point. Launch with python -I -X utf8 app [mode]."""
import contextlib
import http.client
import json
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path

import yaml

from routes import runtime
from server import manage
from store import Store, UserError, atomic_write, require


@contextlib.contextmanager
def exclusive(root, name):
    import msvcrt
    with (root / (name+'.lock')).open('a+b') as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise UserError('已有同类窗口运行，请先关闭。') from None
        try:
            yield
        finally:
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def probe(host, port, key=None):
    conn = http.client.HTTPConnection(host, port, timeout=3)
    try:
        hdr = {'Authorization':'Bearer '+key} if key else {}
        conn.request('GET','/v1/models',headers=hdr)
        res = conn.getresponse()
        return res.status, json.loads(res.read()) if res.status == 200 else {}
    finally:
        conn.close()


def verify(proc, cfg, key):
    host, port = cfg['host'],cfg['port']
    end = time.monotonic()+120
    while time.monotonic()<end:
        require(proc.poll() is None, 'LiteLLM 提前退出，请检查上面的日志。')
        try:
            status, _ = probe(host, port)
            if status != 503:
                break
        except (OSError, http.client.HTTPException):
            pass
        time.sleep(1)
    else:
        raise UserError('启动超时。请确认虚拟环境与本机网络正常。')
    require(status in (401,403), '网关未按预期拒绝匿名列表请求，已停止。')
    status, data = probe(host,port,key)
    require(status==200 and data.get('data'), '网关未返回模型，请检查配置。')
    print('GATEWAY OK   http://%s:%d/v1' % (host,port))
    print('可见别名', ', '.join(x['id'] for x in data['data']), flush=True)


def start(store):
    obj = store.read()
    cfg = obj['config']
    spec, env_keys = runtime(obj)
    exe = Path(sys.executable).with_name('litellm.exe')
    require(exe.is_file(), '未找到 LiteLLM，请再次运行 Install.cmd。')
    with socket.socket() as s:
        try:
            s.bind((cfg['host'],cfg['port']))
        except OSError:
            raise UserError('网关端口已被占用或地址未分配给本机，请在管理页修改。') from None
    # A new file for each launch. The generated YAML never contains credential values.
    path = store.root / ('runtime-'+secrets.token_hex(8)+'.yaml')
    env = dict(os.environ)
    for k in ('DATABASE_URL','DIRECT_URL','WORKER_CONFIG','CONFIG_FILE_PATH','LITELLM_CONFIG'):
        env.pop(k, None)
    env.update(env_keys)
    env.update(PYTHONUTF8='1', DISABLE_ADMIN_UI='true',
               LITELLM_LOCAL_MODEL_COST_MAP='true', LITELLM_DISABLE_LATEST_RELEASE_CHECK='true')
    print('按 Ctrl+C 停止网关。若只修改了模型列表，重启后生效。')
    if cfg['host']!='127.0.0.1':
        print('已选择局域网 HTTP 地址。仅在受信任网络中使用，请限制防火墙来源。')
    try:
        atomic_write(path, yaml.safe_dump(spec, sort_keys=False, allow_unicode=True).encode())
        proc = subprocess.Popen([str(exe),'--config',str(path),'--host',cfg['host'],
                                 '--port',str(cfg['port'])], env=env, cwd=store.root)
        try:
            verify(proc,cfg,obj['master'])
            require(proc.wait()==0,'LiteLLM 已退出，请查看日志。')
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
    finally:
        path.unlink(missing_ok=True)


def main(mode):
    require(os.name=='nt','当前版本需要 Windows。')
    store = Store(Path(os.environ['LOCALAPPDATA'])/'OnePortDesk')
    store.root.mkdir(parents=True,exist_ok=True)
    if mode=='start':
        with exclusive(store.root,'gateway'):
            start(store)
    elif mode=='copy':
        key = store.read()['master']
        subprocess.run(['powershell.exe','-NoProfile','-Command',
                        'Set-Clipboard -Value ([Console]::ReadLine())'],
                       input=(key+'\r\n').encode('ascii'),check=True)
        print('管理员密钥已复制。仅供本人使用，粘贴后请清理剪贴板。')
    elif mode in ('init','manage','rotate'):
        with exclusive(store.root,'editor'):
            obj = store.init()
            if mode=='rotate':
                if input('需要重启网关并更新客户端。输入 YES 生成新密钥：')=='YES':
                    obj['master']='sk-'+secrets.token_urlsafe(32)
                    store.write(obj)
                    print('已更换，重启后请用 Copy-Key.cmd 获取新密钥。')
            else:
                manage(store)
    else:
        raise UserError('可用命令：manage、start、copy、rotate。')


if __name__=='__main__':
    try:
        main(sys.argv[1] if len(sys.argv)>1 else 'manage')
    except KeyboardInterrupt:
        print('已停止。')
    except UserError as exc:
        print('提示：', exc)
        sys.exit(1)
    except Exception as exc:
        print('启动失败。请检查系统账户、目录权限和安装状态。', type(exc).__name__)
        sys.exit(1)
