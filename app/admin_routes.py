from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from app import db
from app.models import User, Role, SystemSetting
from functools import wraps

bp = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role.name != 'admin':
            flash('您没有权限访问此页面', 'error')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/')
@login_required
@admin_required
def index():
    return render_template('admin/index.html')

# --- 用户管理 ---

@bp.route('/users')
@login_required
@admin_required
def users():
    return render_template('admin/users.html')

@bp.route('/api/users')
@login_required
@admin_required
def api_users():
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 10, type=int)
    
    pagination = User.query.paginate(page=page, per_page=limit, error_out=False)
    
    data = []
    for user in pagination.items:
        data.append({
            'id': user.id,
            'username': user.username,
            'role_name': user.role.name if user.role else '无',
            'role_description': user.role.description if user.role else ''
        })
        
    return jsonify({
        'code': 0,
        'msg': '',
        'count': pagination.total,
        'data': data
    })

@bp.route('/api/user', methods=['POST'])
@login_required
@admin_required
def add_user():
    data = request.form
    username = data.get('username')
    password = data.get('password')
    role_id = data.get('role_id')
    
    if User.query.filter_by(username=username).first():
        return jsonify({'code': 1, 'msg': '用户名已存在'})
        
    user = User(username=username, role_id=role_id)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify({'code': 0, 'msg': '添加成功'})

@bp.route('/api/user/<int:id>', methods=['PUT'])
@login_required
@admin_required
def update_user(id):
    user = db.session.get(User, id)
    if not user:
        return jsonify({'code': 1, 'msg': '用户不存在'})
        
    data = request.form
    # 如果提供了密码则修改，否则保留原密码
    password = data.get('password')
    if password:
        user.set_password(password)
        
    role_id = data.get('role_id')
    if role_id:
        user.role_id = role_id
        
    db.session.commit()
    return jsonify({'code': 0, 'msg': '更新成功'})

@bp.route('/api/user/<int:id>', methods=['DELETE'])
@login_required
@admin_required
def delete_user(id):
    if id == current_user.id:
        return jsonify({'code': 1, 'msg': '不能删除自己'})
        
    user = db.session.get(User, id)
    if user:
        db.session.delete(user)
        db.session.commit()
        return jsonify({'code': 0, 'msg': '删除成功'})
    return jsonify({'code': 1, 'msg': '用户不存在'})

# --- 角色管理 ---

@bp.route('/roles')
@login_required
@admin_required
def roles():
    return render_template('admin/roles.html')

@bp.route('/api/roles')
@login_required
@admin_required
def api_roles():
    roles = Role.query.all()
    data = [{'id': r.id, 'name': r.name, 'description': r.description} for r in roles]
    return jsonify({'code': 0, 'msg': '', 'count': len(data), 'data': data})

# --- 系统设置 ---

@bp.route('/settings')
@login_required
@admin_required
def settings():
    settings = SystemSetting.query.all()
    settings_dict = {s.key: s.value for s in settings}
    return render_template('admin/settings.html', settings=settings_dict)

@bp.route('/api/settings', methods=['POST'])
@login_required
@admin_required
def update_settings():
    data = request.form
    for key, value in data.items():
        setting = SystemSetting.query.filter_by(key=key).first()
        if not setting:
            setting = SystemSetting(key=key)
            db.session.add(setting)
        setting.value = value
    
    db.session.commit()
    return jsonify({'code': 0, 'msg': '保存成功'})
