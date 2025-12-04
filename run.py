from app import create_app, db
from app.models import SystemLog

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {'db': db, 'SystemLog': SystemLog}

if __name__ == '__main__':
    app.run(debug=True)
