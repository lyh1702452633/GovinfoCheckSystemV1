from app import create_app, db
from app.models import User, Role

app = create_app()

def init_db():
    """初始化数据库数据"""
    with app.app_context():
        # 创建角色
        admin_role = Role.query.filter_by(name='admin').first()
        if not admin_role:
            admin_role = Role(name='admin', description='超级管理员，拥有所有权限')
            db.session.add(admin_role)
        
        user_role = Role.query.filter_by(name='user').first()
        if not user_role:
            user_role = Role(name='user', description='普通用户，仅查看权限')
            db.session.add(user_role)
            
        db.session.commit()
        
        # 创建管理员用户
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin_user = User(username='admin', role=admin_role)
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            print("已创建管理员账户: admin / admin123")
            
        db.session.commit()
        print("初始化数据完成！")

if __name__ == '__main__':
    init_db()
