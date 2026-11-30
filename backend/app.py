import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_mail import Mail, Message
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy(); jwt = JWTManager(); mail = Mail(); migrate = Migrate()

ROLES = {"student", "faculty", "admin", "parent"}

class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")
    verified = db.Column(db.Boolean, default=False)
    otp = db.Column(db.String(6)); otp_expires_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    student = db.relationship("Student", back_populates="user", uselist=False, cascade="all,delete-orphan", foreign_keys="Student.user_id")
    notifications = db.relationship("Notification", back_populates="user", cascade="all,delete-orphan")
    def public(self): return {"id": self.id, "name": self.name, "email": self.email, "role": self.role, "verified": self.verified}

class Student(db.Model):
    __tablename__ = "students"
    id = db.Column(db.Integer, primary_key=True); user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    roll_number = db.Column(db.String(40), unique=True, nullable=False); department = db.Column(db.String(100)); semester = db.Column(db.Integer, default=1)
    parent_id = db.Column(db.Integer, db.ForeignKey("users.id")); study_hours = db.Column(db.Float, default=0)
    user = db.relationship("User", back_populates="student", foreign_keys=[user_id])
    attendance = db.relationship("Attendance", cascade="all,delete-orphan"); marks = db.relationship("Mark", cascade="all,delete-orphan")

class Subject(db.Model):
    __tablename__ = "subjects"
    id = db.Column(db.Integer, primary_key=True); code = db.Column(db.String(20), unique=True, nullable=False); name = db.Column(db.String(120), nullable=False)
    department = db.Column(db.String(100)); faculty_id = db.Column(db.Integer, db.ForeignKey("users.id"))

class Attendance(db.Model):
    __tablename__ = "attendance"
    id = db.Column(db.Integer, primary_key=True); student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True); subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    date = db.Column(db.Date, nullable=False); present = db.Column(db.Boolean, nullable=False)
    __table_args__ = (db.UniqueConstraint("student_id", "subject_id", "date"),)

class Mark(db.Model):
    __tablename__ = "marks"
    id = db.Column(db.Integer, primary_key=True); student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True); subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    kind = db.Column(db.String(20), nullable=False); score = db.Column(db.Float, nullable=False); maximum = db.Column(db.Float, nullable=False); recorded_at = db.Column(db.DateTime, default=datetime.utcnow)

class Prediction(db.Model):
    __tablename__ = "predictions"
    id = db.Column(db.Integer, primary_key=True); student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False); score = db.Column(db.Float, nullable=False); probability = db.Column(db.Float, nullable=False); risk_level = db.Column(db.String(20), nullable=False); weaknesses = db.Column(db.JSON, default=list); created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Notification(db.Model):
    __tablename__ = "notifications"
    id = db.Column(db.Integer, primary_key=True); user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False); title = db.Column(db.String(160), nullable=False); body = db.Column(db.Text, nullable=False); read = db.Column(db.Boolean, default=False); created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship("User", back_populates="notifications")

class AuditLog(db.Model):
    __tablename__ = "logs"
    id = db.Column(db.Integer, primary_key=True); user_id = db.Column(db.Integer, nullable=True); action = db.Column(db.String(120), nullable=False); detail = db.Column(db.JSON); created_at = db.Column(db.DateTime, default=datetime.utcnow)

def current_user(): return db.session.get(User, int(get_jwt_identity()))
def allowed(*roles):
    def deco(fn):
        @jwt_required()
        def wrapped(*args, **kwargs):
            if current_user().role not in roles: return jsonify(error="Forbidden"), 403
            return fn(*args, **kwargs)
        wrapped.__name__ = fn.__name__; return wrapped
    return deco
def body(required=()):
    data = request.get_json(silent=True) or {}
    missed = [x for x in required if data.get(x) in (None, "")]
    if missed: return None, (jsonify(error=f"Missing: {', '.join(missed)}"), 400)
    return data, None
def student_metrics(student):
    rows = student.attendance; attendance = 100 * sum(x.present for x in rows) / len(rows) if rows else 0
    marks = student.marks; average = 100 * sum(x.score / x.maximum for x in marks) / len(marks) if marks else 0
    weak = []
    for subject in Subject.query.all():
        own = [m for m in marks if m.subject_id == subject.id]
        if own and 100 * sum(m.score/m.maximum for m in own)/len(own) < 55: weak.append(subject.name)
    return round(attendance, 1), round(average, 1), weak

def create_app():
    app = Flask(__name__)
    app.config.update(SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///smart_classroom.db"), SQLALCHEMY_TRACK_MODIFICATIONS=False, SECRET_KEY=os.getenv("SECRET_KEY", "dev-only-change-me"), JWT_SECRET_KEY=os.getenv("JWT_SECRET_KEY", "dev-only-change-me"), JWT_ACCESS_TOKEN_EXPIRES=timedelta(hours=8), MAIL_SERVER=os.getenv("MAIL_SERVER"), MAIL_PORT=int(os.getenv("MAIL_PORT", 587)), MAIL_USE_TLS=True, MAIL_USERNAME=os.getenv("MAIL_USERNAME"), MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"), MAIL_DEFAULT_SENDER=os.getenv("MAIL_DEFAULT_SENDER", "noreply@smartclassroom.local"))
    db.init_app(app); jwt.init_app(app); mail.init_app(app); migrate.init_app(app, db); CORS(app, resources={r"/api/*": {"origins": os.getenv("CORS_ORIGINS", "*").split(",")}})
    limiter = Limiter(get_remote_address, app=app, default_limits=["200/hour"])
    @app.after_request
    def security(response):
        response.headers["X-Content-Type-Options"]="nosniff"; response.headers["X-Frame-Options"]="DENY"; response.headers["Referrer-Policy"]="strict-origin-when-cross-origin"; return response
    @app.get("/api/health")
    def health(): return {"status":"ok", "time":datetime.now(timezone.utc).isoformat()}
    @app.post("/api/auth/register")
    @limiter.limit("5/minute")
    def register():
        data, err = body(("name","email","password","role"));
        if err:return err
        if data["role"] not in ROLES or len(data["password"]) < 10:return jsonify(error="Invalid role or password must be at least 10 characters"),400
        if User.query.filter_by(email=data["email"].lower()).first():return jsonify(error="Email already registered"),409
        otp="123456" if app.testing else str(__import__('secrets').randbelow(900000)+100000)
        user=User(name=data["name"], email=data["email"].lower(), password_hash=generate_password_hash(data["password"]), role=data["role"], otp=otp, otp_expires_at=datetime.utcnow()+timedelta(minutes=15)); db.session.add(user); db.session.flush()
        if user.role=="student": db.session.add(Student(user_id=user.id, roll_number=data.get("roll_number", f"STU{user.id:05d}"), department=data.get("department")))
        db.session.commit()
        if app.config["MAIL_SERVER"]:
            mail.send(Message("Verify your Smart Classroom account", recipients=[user.email], body=f"Your verification code is {otp}. It expires in 15 minutes."))
        return jsonify(message="Verification code sent", user=user.public()),201
    @app.post("/api/auth/verify-otp")
    def verify_otp():
        data,err=body(("email","otp"));
        if err:return err
        user=User.query.filter_by(email=data["email"].lower()).first()
        if not user or user.otp!=data["otp"] or not user.otp_expires_at or user.otp_expires_at<datetime.utcnow():return jsonify(error="Invalid or expired code"),400
        user.verified=True; user.otp=None; db.session.commit(); return {"message":"Account verified"}
    @app.post("/api/auth/login")
    @limiter.limit("10/minute")
    def login():
        data,err=body(("email","password"));
        if err:return err
        user=User.query.filter_by(email=data["email"].lower()).first()
        if not user or not check_password_hash(user.password_hash,data["password"]):return jsonify(error="Invalid credentials"),401
        return {"access_token":create_access_token(identity=str(user.id), additional_claims={"role":user.role}), "user":user.public()}
    @app.post("/api/auth/forgot-password")
    @limiter.limit("3/minute")
    def forgot():
        data,err=body(("email",));
        if err:return err
        user=User.query.filter_by(email=data["email"].lower()).first()
        if user:
            user.otp=str(__import__('secrets').randbelow(900000)+100000); user.otp_expires_at=datetime.utcnow()+timedelta(minutes=15); db.session.commit()
        return {"message":"If the account exists, recovery instructions were sent."}
    @app.get("/api/me")
    @jwt_required()
    def me(): return current_user().public()
    @app.get("/api/dashboard")
    @jwt_required()
    def dashboard():
        user=current_user(); students=Student.query.all()
        if user.role=="student": students=[user.student]
        if user.role=="parent": students=Student.query.filter_by(parent_id=user.id).all()
        cards=[]
        for s in students:
            att,avg,weak=student_metrics(s); last=Prediction.query.filter_by(student_id=s.id).order_by(Prediction.created_at.desc()).first()
            cards.append({"student_id":s.id,"name":s.user.name,"roll_number":s.roll_number,"attendance":att,"average":avg,"risk":last.risk_level if last else "Unknown","risk_probability":last.probability if last else None,"weaknesses":weak})
        return {"role":user.role,"students":cards,"kpis":{"students":len(cards),"at_risk":sum(c["risk"] in ("High","Critical") for c in cards),"attendance":round(sum(c["attendance"] for c in cards)/len(cards),1) if cards else 0,"average":round(sum(c["average"] for c in cards)/len(cards),1) if cards else 0}}
    @app.get("/api/subjects")
    @jwt_required()
    def subjects():
        return {"items":[{"id":s.id,"code":s.code,"name":s.name} for s in Subject.query.order_by(Subject.name).all()]}
    @app.get("/api/records")
    @jwt_required()
    def records():
        user=current_user(); sid=request.args.get("student_id",type=int)
        if user.role=="student": sid=user.student.id if user.student else None
        elif user.role=="parent":
            allowed_ids=[s.id for s in Student.query.filter_by(parent_id=user.id).all()]
            if sid not in allowed_ids: return jsonify(error="Forbidden"),403
        query=Student.query
        if user.role=="parent" and not sid: query=query.filter(Student.id.in_(allowed_ids))
        if sid: query=query.filter_by(id=sid)
        students=query.all()
        ids=[s.id for s in students]
        attendance=Attendance.query.filter(Attendance.student_id.in_(ids)).order_by(Attendance.date.desc()).limit(300).all() if ids else []
        marks=Mark.query.filter(Mark.student_id.in_(ids)).order_by(Mark.recorded_at.desc()).limit(300).all() if ids else []
        return {"attendance":[{"student_id":r.student_id,"student":db.session.get(Student,r.student_id).user.name,"subject_id":r.subject_id,"subject":db.session.get(Subject,r.subject_id).name,"date":r.date.isoformat(),"present":r.present} for r in attendance],"marks":[{"student_id":r.student_id,"student":db.session.get(Student,r.student_id).user.name,"subject_id":r.subject_id,"subject":db.session.get(Subject,r.subject_id).name,"kind":r.kind,"score":r.score,"maximum":r.maximum,"date":r.recorded_at.date().isoformat()} for r in marks]}
    @app.get("/api/students")
    @allowed("faculty","admin")
    def students():
        q=request.args.get("q", "").lower(); page=max(1,int(request.args.get("page",1))); per=min(100,max(1,int(request.args.get("per_page",20))))
        query=Student.query.join(User).filter((User.name.ilike(f"%{q}%")) | (Student.roll_number.ilike(f"%{q}%"))) if q else Student.query
        p=query.paginate(page=page,per_page=per,error_out=False)
        return {"items":[{"id":s.id,"name":s.user.name,"email":s.user.email,"roll_number":s.roll_number,"department":s.department,"semester":s.semester} for s in p.items],"total":p.total,"page":page,"pages":p.pages}
    @app.post("/api/attendance")
    @allowed("faculty","admin")
    def record_attendance():
        data,err=body(("student_id","subject_id","date","present"));
        if err:return err
        row=Attendance.query.filter_by(student_id=data["student_id"],subject_id=data["subject_id"],date=datetime.fromisoformat(data["date"]).date()).first()
        if not row: row=Attendance(student_id=data["student_id"],subject_id=data["subject_id"],date=datetime.fromisoformat(data["date"]).date(),present=bool(data["present"])); db.session.add(row)
        else: row.present=bool(data["present"])
        db.session.add(AuditLog(user_id=current_user().id,action="attendance.record",detail=data)); db.session.commit(); return {"id":row.id},201
    @app.post("/api/marks")
    @allowed("faculty","admin")
    def record_mark():
        data,err=body(("student_id","subject_id","kind","score","maximum"));
        if err:return err
        try: score,maximum=float(data["score"]),float(data["maximum"])
        except ValueError:return jsonify(error="Scores must be numeric"),400
        if maximum<=0 or score<0 or score>maximum:return jsonify(error="Invalid score range"),400
        row=Mark(student_id=data["student_id"],subject_id=data["subject_id"],kind=data["kind"],score=score,maximum=maximum); db.session.add(row); db.session.commit(); return {"id":row.id},201
    @app.post("/api/predictions")
    @jwt_required()
    def predict():
        data=request.get_json(silent=True) or {}; target=data.get("student_id")
        user=current_user(); student=db.session.get(Student,target) if target else user.student
        if not student:return jsonify(error="Student not found"),404
        if user.role=="student" and student.user_id!=user.id:return jsonify(error="Forbidden"),403
        if user.role=="parent" and student.parent_id!=user.id:return jsonify(error="Forbidden"),403
        att,avg,weak=student_metrics(student); assignment=float(data.get("assignment_completion",avg)); previous=float(data.get("previous_marks",avg)); study=float(data.get("study_hours",student.study_hours or 0)); quiz=float(data.get("quiz_marks",avg))
        from ml.predictor import predict_risk
        result=predict_risk([att,assignment,quiz,avg,previous,study])
        risk=result["risk_level"]; rec=[]
        if att<75:rec.append("Attend every scheduled class until attendance is above 75%.")
        if weak:rec.append("Prioritise weekly revision in: "+", ".join(weak)+".")
        if study<8:rec.append("Schedule at least 8 focused study hours each week.")
        if not rec:rec.append("Maintain your study rhythm and attempt enrichment exercises.")
        row=Prediction(student_id=student.id,score=result["performance_score"],probability=result["probability"],risk_level=risk,weaknesses=weak); db.session.add(row); db.session.commit()
        return {**result,"attendance":att,"average":avg,"weak_subjects":weak,"recommendations":rec}
    @app.get("/api/notifications")
    @jwt_required()
    def notifications(): return {"items":[{"id":n.id,"title":n.title,"body":n.body,"read":n.read,"created_at":n.created_at.isoformat()} for n in current_user().notifications[-50:][::-1]]}
    @app.post("/api/notifications")
    @allowed("faculty","admin")
    def notify():
        data,err=body(("user_id","title","body"));
        if err:return err
        n=Notification(user_id=data["user_id"],title=data["title"],body=data["body"]); db.session.add(n); db.session.commit(); return {"id":n.id},201
    @app.get("/api/reports/<fmt>")
    @jwt_required()
    def report(fmt):
        user=current_user(); student=user.student if user.role=="student" else db.session.get(Student,request.args.get("student_id",type=int))
        if not student:return jsonify(error="student_id required"),400
        if user.role=="parent" and student.parent_id!=user.id:return jsonify(error="Forbidden"),403
        from reports.generator import export_report
        path=export_report(student,fmt); return send_file(path,as_attachment=True,download_name=Path(path).name)
    @app.cli.command("seed")
    def seed():
        if User.query.first(): print("Database already seeded"); return
        admin=User(name="System Admin",email="admin@smartclassroom.local",password_hash=generate_password_hash("ChangeMe123!"),role="admin",verified=True); db.session.add(admin)
        faculty=User(name="Dr. Anika Sharma",email="faculty@smartclassroom.local",password_hash=generate_password_hash("ChangeMe123!"),role="faculty",verified=True); db.session.add(faculty); db.session.flush()
        subjects=[Subject(code="MTH101",name="Mathematics",faculty_id=faculty.id),Subject(code="CSC101",name="Computer Science",faculty_id=faculty.id)]; db.session.add_all(subjects); db.session.flush()
        for i,name in enumerate(["Aarav Patel","Meera Singh","Kabir Rao","Isha Nair"]):
            u=User(name=name,email=f"student{i+1}@smartclassroom.local",password_hash=generate_password_hash("ChangeMe123!"),role="student",verified=True); db.session.add(u); db.session.flush(); s=Student(user_id=u.id,roll_number=f"2026CS{i+1:03}",department="Computer Science",semester=3,study_hours=5+i*2); db.session.add(s); db.session.flush()
            for sub in subjects:
                for day in range(10): db.session.add(Attendance(student_id=s.id,subject_id=sub.id,date=datetime.utcnow().date()-timedelta(days=day),present=(day+i)%5!=0))
                db.session.add(Mark(student_id=s.id,subject_id=sub.id,kind="quiz",score=55+i*8,maximum=100))
        db.session.commit(); print("Seeded demo accounts")
    with app.app_context(): db.create_all()
    return app

app=create_app()
