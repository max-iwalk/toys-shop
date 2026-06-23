import os
import functools
from flask import request, jsonify, g
from werkzeug.security import check_password_hash
import db

INTERNAL_KEY = os.environ.get('INTERNAL_KEY', 'change-me-internal-key')
PARENT_TOKEN = os.environ.get('PARENT_TOKEN', 'change-me-parent-token')


def parent_login_required(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        token = request.headers.get('X-Parent-Token', '') or request.cookies.get('parent_token', '')
        if token != PARENT_TOKEN:
            return jsonify({'error': '需要家长登录'}), 401
        return fn(*args, **kwargs)
    return wrapper


def internal_required(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        key = request.headers.get('X-Internal-Key', '')
        if key != INTERNAL_KEY:
            return jsonify({'error': '内部接口拒绝访问'}), 403
        return fn(*args, **kwargs)
    return wrapper


def parent_login(username, password):
    row = db.query_one('SELECT * FROM parents WHERE username = ?', (username,))
    if row and check_password_hash(row['password_hash'], password):
        return row['id']
    return None