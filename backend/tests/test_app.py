import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]))
from app import create_app, db
def test_health_and_login(tmp_path):
    app=create_app(); app.config.update(TESTING=True,SQLALCHEMY_DATABASE_URI=f"sqlite:///{tmp_path/'test.db'}")
    with app.app_context(): db.drop_all(); db.create_all()
    c=app.test_client(); r=c.post('/api/auth/register',json={'name':'A','email':'a@example.com','password':'longpassword1','role':'student'}); assert r.status_code==201
    assert c.post('/api/auth/login',json={'email':'a@example.com','password':'longpassword1'}).status_code==200
