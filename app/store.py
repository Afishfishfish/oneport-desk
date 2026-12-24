"""User-specific state. Only encrypted blobs are persisted by this module."""
import ctypes as ct
import json
import os
import secrets
import tempfile
from pathlib import Path


class UserError(Exception):
    """A safe message that can be displayed to a user."""


def require(ok, message):
    if not ok:
        raise UserError(message)


def dpapi(data, decrypt=False):
    """Windows protects the blob for the current account, not the entire machine."""
    class Blob(ct.Structure):
        _fields_ = [('size', ct.c_uint32), ('buf', ct.c_void_p)]

    buf = ct.create_string_buffer(data)
    src = Blob(len(data), ct.addressof(buf))
    dst = Blob()
    lib = ct.WinDLL('crypt32', use_last_error=True)
    api = lib.CryptUnprotectData if decrypt else lib.CryptProtectData
    if not api(ct.byref(src), None, None, None, None, 1, ct.byref(dst)):
        raise ct.WinError(ct.get_last_error())
    try:
        return ct.string_at(dst.buf, dst.size)
    finally:
        ct.windll.kernel32.LocalFree(ct.c_void_p(dst.buf))


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


class Store:
    def __init__(self, root, codec=dpapi):
        self.root = Path(root)
        self.path = self.root / 'desk.dpapi'
        self.codec = codec

    def read(self):
        if not self.path.exists():
            raise UserError('请先运行 Install.cmd 初始化当前账户。')
        raw = self.codec(self.path.read_bytes(), True)
        obj = json.loads(raw)
        require(obj.get('version') == 1, '无法读取这个版本的配置。')
        return obj

    def write(self, state):
        packed = self.codec(json.dumps(state).encode())
        require(json.loads(self.codec(packed, True)) == state, '密钥存储自检失败。')
        atomic_write(self.path, packed)

    def init(self):
        if self.path.exists():
            return self.read()
        obj = dict(version=1, master='sk-' + secrets.token_urlsafe(32),
                   revision=0, previous=None,
                   config=dict(host='127.0.0.1', port=4000, routes=[]))
        self.write(obj)
        return obj
