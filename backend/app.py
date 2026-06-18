# backend/main.py
from datetime import datetime, timedelta
import os
from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, status, Body, Query
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean, func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import bcrypt
import httpx

from database import engine, SessionLocal, Base

# ---------- Piston API ----------
PISTON_URL = "https://piston-api.piston.workers.dev/api/v2/execute"
language_map = {
    "python": ("python", "3.10.0"),
    "javascript": ("javascript", "18.15.0"),
    "cpp": ("c++", "10.2.0"),
}

def run_code_sync(language: str, code: str, stdin: str = "") -> dict:
    """Execute code synchronously using Piston API and return stdout, stderr, exit_code."""
    lang_name, version = language_map.get(language, ("python", "3.10.0"))
    piston_data = {
        "language": lang_name,
        "version": version,
        "files": [{"name": "main", "content": code}],
        "stdin": stdin,
        "args": [],
        "run_timeout": 5000,
        "compile_timeout": 10000,
        "run_memory_limit": -1,
        "compile_memory_limit": -1,
    }
    try:
        with httpx.Client(timeout=15) as client:
            resp = client.post(PISTON_URL, json=piston_data)
            if resp.status_code != 200:
                return {"stdout": "", "stderr": "Piston API error", "exit_code": 1}
            result = resp.json()
            run = result.get("run", {})
            return {
                "stdout": run.get("stdout", ""),
                "stderr": run.get("stderr", ""),
                "exit_code": run.get("code", 1),
            }
    except Exception as e:
        return {"stdout": "", "stderr": f"Execution error: {str(e)}", "exit_code": 1}

# ---------- مدل‌های دیتابیس ----------
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, unique=True, nullable=False)
    username = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    total_score = Column(Integer, default=0)
    is_admin = Column(Boolean, default=False)

class Competition(Base):
    __tablename__ = "competitions"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    type = Column(String, nullable=False)  # 'puzzle' or 'story'
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    is_active = Column(Boolean, default=True)

class Problem(Base):
    __tablename__ = "problems"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
    answer = Column(String, nullable=False)
    points = Column(Integer, default=100)
    stdin = Column(String, nullable=True)

class CompetitionProblem(Base):
    __tablename__ = "competition_problems"
    id = Column(Integer, primary_key=True, index=True)
    competition_id = Column(Integer, ForeignKey("competitions.id"))
    problem_id = Column(Integer, ForeignKey("problems.id"))
    order = Column(Integer, nullable=True)

class Participant(Base):
    __tablename__ = "participants"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    competition_id = Column(Integer, ForeignKey("competitions.id"))
    joined_at = Column(DateTime, default=datetime.utcnow)
    score = Column(Integer, default=0)
    completed = Column(Boolean, default=False)
    finish_time = Column(DateTime, nullable=True)

class Submission(Base):
    __tablename__ = "submissions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    competition_id = Column(Integer, ForeignKey("competitions.id"))
    problem_id = Column(Integer, ForeignKey("problems.id"))
    is_correct = Column(Boolean, default=False)
    submitted_at = Column(DateTime, default=datetime.utcnow)

class Challenge(Base):
    __tablename__ = "challenges"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
    difficulty = Column(String, nullable=False)
    category = Column(String, nullable=False)
    points = Column(Integer, default=100)
    answer = Column(String, nullable=False)
    stdin = Column(String, nullable=True)

class UserChallenge(Base):
    __tablename__ = "user_challenges"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    challenge_id = Column(Integer, ForeignKey("challenges.id"))
    solved = Column(Boolean, default=False)
    attempts = Column(Integer, default=0)
    solved_at = Column(DateTime, nullable=True)

# ایجاد جداول
Base.metadata.create_all(bind=engine)

# ---------- تنظیمات امنیتی ----------
SECRET_KEY = "a3f8b2c1d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/token")

# ---------- اسکیم‌های Pydantic ----------
class UserCreate(BaseModel):
    full_name: str
    username: str
    password: str

class UserOut(BaseModel):
    full_name: str
    username: str
    total_score: int = 0
    is_admin: bool = False
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class SubmitAnswer(BaseModel):
    problem_id: int
    answer: str

class SubmitCode(BaseModel):
    problem_id: int
    code: str
    language: str = "python"

class ChallengeOut(BaseModel):
    id: int
    title: str
    description: str
    difficulty: str
    category: str
    points: int
    solved: bool = False
    class Config:
        from_attributes = True

class ChallengeDetailOut(ChallengeOut):
    stdin: Optional[str] = None

class SubmitChallenge(BaseModel):
    answer: str

class SubmitChallengeCode(BaseModel):
    code: str
    language: str = "python"

class ChallengeCreate(BaseModel):
    title: str
    description: str
    difficulty: str
    category: str
    points: int
    answer: str
    stdin: Optional[str] = ""

class CompetitionCreate(BaseModel):
    title: str
    type: str
    start_time: datetime
    end_time: datetime

# ---------- توابع کمکی ----------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8')[:72], bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise credentials_exception
    return user

def get_current_admin_user(current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="دسترسی فقط برای ادمین")
    return current_user

from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

# وابستگی اختیاری برای کاربر مهمان
auth_scheme_optional = HTTPBearer(auto_error=False)

def get_current_user_optional(
    token: Optional[str] = Depends(auth_scheme_optional),
    db: Session = Depends(get_db)
) -> Optional[User]:
    if token is None:
        return None
    try:
        payload = jwt.decode(token.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            return None
    except JWTError:
        return None
    user = db.query(User).filter(User.username == username).first()
    return user

# ---------- Seed ----------
def seed_data():
    db = SessionLocal()
    try:
        # ادمین پیش‌فرض
        if not db.query(User).filter(User.username == "admin").first():
            admin_user = User(
                full_name="Admin",
                username="admin",
                hashed_password=hash_password("1391"),
                is_admin=True,
                total_score=0
            )
            db.add(admin_user)
            db.commit()

        # چالش‌های نمونه
        if db.query(Challenge).count() == 0:
            challenges = [
                Challenge(title="Hello World", description="تابعی بنویس که 'Hello World' را چاپ کند", difficulty="easy", category="basics", points=10, answer="Hello World", stdin=""),
                Challenge(title="جمع دو عدد", description="برنامه‌ای بنویس که دو عدد صحیح از ورودی بخواند و مجموع آنها را چاپ کند. ورودی نمونه: 2 و 2", difficulty="easy", category="math", points=15, answer="4", stdin="2\n2"),
                Challenge(title="Palindrome Check", description="برنامه‌ای بنویس که یک رشته از ورودی بگیرد و اگر پالیندروم بود 'yes' وگرنه 'no' چاپ کند. ورودی نمونه: racecar", difficulty="medium", category="strings", points=30, answer="yes", stdin="racecar"),
                Challenge(title="Fibonacci 5th", description="جمله پنجم دنباله فیبوناچی (1,1,2,3,5) را محاسبه و چاپ کن", difficulty="medium", category="algorithms", points=35, answer="5", stdin=""),
                Challenge(title="Factorial of 5", description="فاکتوریل 5 را حساب کن", difficulty="easy", category="math", points=20, answer="120", stdin=""),
                Challenge(title="Binary Search", description="آرایه مرتب [1,3,5,7,9] و عدد 5 داده شده است. ایندکس عدد 5 را با جستجوی دودویی برگردان (0-based).", difficulty="medium", category="algorithms", points=50, answer="2", stdin=""),
            ]
            db.add_all(challenges)
            db.commit()

        # مسابقات و مسائل نمونه
        if db.query(Competition).count() == 0:
            comp_puzzle = Competition(
                title="چالش هفتگی الگوریتم",
                type="puzzle",
                start_time=datetime.utcnow() + timedelta(minutes=10),
                end_time=datetime.utcnow() + timedelta(hours=2)
            )
            comp_story = Competition(
                title="داستان اژدهای کد",
                type="story",
                start_time=datetime.utcnow() + timedelta(days=1),
                end_time=datetime.utcnow() + timedelta(days=1, hours=3)
            )
            db.add_all([comp_puzzle, comp_story])
            db.flush()

            problems = [
                Problem(title="Hello World", description="تابعی بنویس که 'Hello World' را چاپ کند", answer="Hello World", points=10, stdin=""),
                Problem(title="Sum of Two", description="دو عدد از ورودی بخوان و جمع کن. ورودی: 2 2", answer="4", points=20, stdin="2\n2"),
                Problem(title="Fibonacci 5th", description="فیبوناچی ۵", answer="5", points=30, stdin=""),
                Problem(title="Factorial 5", description="فاکتوریل ۵", answer="120", points=40, stdin=""),
                Problem(title="Palindrome", description="بررسی پالیندروم برای 'radar'", answer="yes", points=50, stdin="radar"),
            ]
            db.add_all(problems)
            db.flush()

            for prob in problems:
                db.add(CompetitionProblem(competition_id=comp_puzzle.id, problem_id=prob.id))
            for i, prob in enumerate(problems[:3]):
                db.add(CompetitionProblem(competition_id=comp_story.id, problem_id=prob.id, order=i+1))

            db.commit()
    finally:
        db.close()

seed_data()

# ---------- اپلیکیشن ----------
app = FastAPI(title="Palestera API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- احراز هویت ----------
@app.post("/api/register", response_model=UserOut)
def register(user: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == user.username).first():
        raise HTTPException(status_code=400, detail="نام کاربری تکراری است")
    if db.query(User).filter(User.full_name == user.full_name).first():
        raise HTTPException(status_code=400, detail="نام کامل تکراری است")
    hashed_pwd = hash_password(user.password)
    db_user = User(full_name=user.full_name, username=user.username, hashed_password=hashed_pwd)
    db.add(db_user)
    try:
        db.commit()
        db.refresh(db_user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="خطای یکتایی")
    return db_user

@app.post("/api/token", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="نام کاربری یا رمز عبور اشتباه است")
    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/users/me", response_model=UserOut)
def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user

# ---------- آمار کلی ----------
@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db)):
    total_users = db.query(User).count()
    total_solved = db.query(UserChallenge).filter(UserChallenge.solved == True).count()
    total_competitions = db.query(Competition).count()
    total_submissions = db.query(Submission).count()
    return {
        "total_users": total_users,
        "total_solved_challenges": total_solved,
        "total_competitions": total_competitions,
        "total_submissions": total_submissions,
    }

# ---------- رتبه‌بندی کلی ----------
@app.get("/api/leaderboard")
def leaderboard(limit: Optional[int] = Query(None, description="تعداد برترین کاربران"), db: Session = Depends(get_db)):
    query = db.query(User).order_by(User.total_score.desc())
    if limit:
        query = query.limit(limit)
    users = query.all()
    result = []
    for u in users:
        solved_count = db.query(UserChallenge).filter(
            UserChallenge.user_id == u.id,
            UserChallenge.solved == True
        ).count()
        result.append({
            "id": u.id,
            "username": u.username,
            "total_score": u.total_score,
            "solved_count": solved_count,
        })
    return result

# ---------- رتبه‌بندی یک مسابقه ----------
@app.get("/api/competitions/{comp_id}/leaderboard")
def competition_leaderboard(comp_id: int, db: Session = Depends(get_db)):
    comp = db.query(Competition).filter(Competition.id == comp_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="مسابقه یافت نشد")
    participants = db.query(Participant).filter(
        Participant.competition_id == comp_id
    ).order_by(Participant.score.desc(), Participant.finish_time.asc()).all()
    result = []
    for p in participants:
        user = db.query(User).filter(User.id == p.user_id).first()
        result.append({
            "username": user.username if user else "Unknown",
            "score": p.score,
            "completed": p.completed,
            "finish_time": p.finish_time.isoformat() if p.finish_time else None,
        })
    return result

# ---------- چالش‌ها ----------
@app.get("/api/challenges", response_model=List[ChallengeOut])
def get_challenges(
    difficulty: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    query = db.query(Challenge)
    if difficulty:
        query = query.filter(Challenge.difficulty == difficulty)
    if category:
        query = query.filter(Challenge.category == category)
    challenges = query.all()

    solved_ids = set()
    if current_user:
        solved_ids = {
            uc.challenge_id for uc in db.query(UserChallenge).filter(
                UserChallenge.user_id == current_user.id,
                UserChallenge.solved == True
            ).all()
        }

    result = []
    for ch in challenges:
        ch_out = ChallengeOut.from_orm(ch)
        ch_out.solved = ch.id in solved_ids
        result.append(ch_out)
    return result

@app.get("/api/challenges/{challenge_id}", response_model=ChallengeDetailOut)
def get_challenge(challenge_id: int, db: Session = Depends(get_db),
                  current_user: User = Depends(get_current_user)):
    ch = db.query(Challenge).filter(Challenge.id == challenge_id).first()
    if not ch:
        raise HTTPException(status_code=404, detail="چالش یافت نشد")
    solved = db.query(UserChallenge).filter(
        UserChallenge.user_id == current_user.id,
        UserChallenge.challenge_id == challenge_id,
        UserChallenge.solved == True
    ).first() is not None
    ch_out = ChallengeDetailOut.from_orm(ch)
    ch_out.solved = solved
    return ch_out

@app.post("/api/challenges/{challenge_id}/submit-code")
def submit_challenge_code(challenge_id: int, payload: SubmitChallengeCode,
                          db: Session = Depends(get_db),
                          current_user: User = Depends(get_current_user)):
    ch = db.query(Challenge).filter(Challenge.id == challenge_id).first()
    if not ch:
        raise HTTPException(status_code=404, detail="چالش یافت نشد")
    existing = db.query(UserChallenge).filter(
        UserChallenge.user_id == current_user.id,
        UserChallenge.challenge_id == challenge_id,
        UserChallenge.solved == True
    ).first()
    if existing:
        raise HTTPException(400, "شما قبلاً این چالش را حل کرده‌اید")

    result = run_code_sync(payload.language, payload.code, ch.stdin or "")
    output = result["stdout"].strip()
    is_correct = (output == ch.answer.strip()) and (result["exit_code"] == 0)

    user_ch = db.query(UserChallenge).filter(
        UserChallenge.user_id == current_user.id,
        UserChallenge.challenge_id == challenge_id
    ).first()
    if not user_ch:
        user_ch = UserChallenge(user_id=current_user.id, challenge_id=challenge_id, attempts=0)
        db.add(user_ch)
    user_ch.attempts += 1
    if is_correct:
        user_ch.solved = True
        user_ch.solved_at = datetime.utcnow()
        current_user.total_score += ch.points
    db.commit()

    return {
        "correct": is_correct,
        "output": output,
        "expected": ch.answer,
        "points_awarded": ch.points if is_correct else 0,
        "total_score": current_user.total_score,
    }

# ---------- مسابقات ----------
@app.get("/api/competitions")
def list_competitions(db: Session = Depends(get_db)):
    comps = db.query(Competition).all()
    now = datetime.utcnow()
    result = []
    for c in comps:
        participant_count = db.query(Participant).filter(Participant.competition_id == c.id).count()
        if now < c.start_time:
            status = "upcoming"
        elif now < c.end_time:
            status = "active"
        else:
            status = "finished"
        result.append({
            "id": c.id,
            "title": c.title,
            "type": c.type,
            "start_time": c.start_time.isoformat(),
            "end_time": c.end_time.isoformat(),
            "participant_count": participant_count,
            "status": status
        })
    return result

@app.get("/api/competitions/{comp_id}")
def competition_detail(comp_id: int, db: Session = Depends(get_db),
                       current_user: User = Depends(get_current_user)):
    comp = db.query(Competition).filter(Competition.id == comp_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="مسابقه یافت نشد")
    now = datetime.utcnow()
    if now < comp.start_time:
        status = "upcoming"
    elif now < comp.end_time:
        status = "active"
    else:
        status = "finished"

    participant = db.query(Participant).filter(
        Participant.user_id == current_user.id,
        Participant.competition_id == comp_id
    ).first()

    response = {
        "id": comp.id,
        "title": comp.title,
        "type": comp.type,
        "start_time": comp.start_time.isoformat(),
        "end_time": comp.end_time.isoformat(),
        "status": status,
        "has_joined": participant is not None,
    }

    if status == "upcoming":
        leaderboard = db.query(User).order_by(User.total_score.desc()).limit(10).all()
        response["leaderboard"] = [{"username": u.username, "score": u.total_score} for u in leaderboard]

    elif status == "active":
        if not participant:
            raise HTTPException(400, "شما عضو این مسابقه نیستید")
        problems = db.query(Problem).join(CompetitionProblem).filter(
            CompetitionProblem.competition_id == comp_id
        ).all()
        solved_ids = [s.problem_id for s in db.query(Submission).filter(
            Submission.user_id == current_user.id,
            Submission.competition_id == comp_id,
            Submission.is_correct == True
        ).all()]
        available = [p for p in problems if p.id not in solved_ids]
        response["problems"] = [
            {"id": p.id, "title": p.title, "description": p.description, "points": p.points, "stdin": p.stdin}
            for p in available
        ]
        response["score"] = participant.score

    elif status == "finished":
        participants = db.query(Participant).filter(Participant.competition_id == comp_id).order_by(
            Participant.score.desc(), Participant.finish_time.asc()
        ).all()
        leaderboard = []
        for p in participants:
            user = db.query(User).filter(User.id == p.user_id).first()
            leaderboard.append({
                "username": user.username,
                "score": p.score,
                "completed": p.completed,
                "finish_time": p.finish_time.isoformat() if p.finish_time else None
            })
        response["leaderboard"] = leaderboard
        subs = db.query(Submission).filter(
            Submission.user_id == current_user.id,
            Submission.competition_id == comp_id
        ).all()
        response["submissions"] = [{"problem_id": s.problem_id, "is_correct": s.is_correct} for s in subs]

    return response

@app.post("/api/competitions/{comp_id}/join")
def join_competition(comp_id: int, db: Session = Depends(get_db),
                     current_user: User = Depends(get_current_user)):
    comp = db.query(Competition).filter(Competition.id == comp_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="مسابقه یافت نشد")
    if datetime.utcnow() >= comp.start_time:
        raise HTTPException(400, "مسابقه شروع شده است")
    existing = db.query(Participant).filter(
        Participant.user_id == current_user.id,
        Participant.competition_id == comp_id
    ).first()
    if existing:
        raise HTTPException(400, "قبلاً عضو شده‌اید")
    participant = Participant(user_id=current_user.id, competition_id=comp_id)
    db.add(participant)
    db.commit()
    return {"message": "عضویت موفق"}

@app.post("/api/competitions/{comp_id}/submit-code")
def submit_competition_code(comp_id: int, payload: SubmitCode,
                            db: Session = Depends(get_db),
                            current_user: User = Depends(get_current_user)):
    comp = db.query(Competition).filter(Competition.id == comp_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="مسابقه یافت نشد")
    now = datetime.utcnow()
    if now < comp.start_time or now >= comp.end_time:
        raise HTTPException(400, "مسابقه فعال نیست")

    participant = db.query(Participant).filter(
        Participant.user_id == current_user.id,
        Participant.competition_id == comp_id
    ).first()
    if not participant:
        raise HTTPException(400, "شما عضو این مسابقه نیستید")

    prob = db.query(Problem).filter(Problem.id == payload.problem_id).first()
    if not prob:
        raise HTTPException(status_code=404, detail="مسئله یافت نشد")

    existing_correct = db.query(Submission).filter(
        Submission.user_id == current_user.id,
        Submission.competition_id == comp_id,
        Submission.problem_id == payload.problem_id,
        Submission.is_correct == True
    ).first()
    if existing_correct:
        return {"correct": True, "score": participant.score, "message": "قبلاً پاسخ صحیح داده‌اید"}

    result = run_code_sync(payload.language, payload.code, prob.stdin or "")
    output = result["stdout"].strip()
    is_correct = (output == prob.answer.strip()) and (result["exit_code"] == 0)

    sub = Submission(
        user_id=current_user.id,
        competition_id=comp_id,
        problem_id=payload.problem_id,
        is_correct=is_correct
    )
    db.add(sub)

    if is_correct:
        participant.score += prob.points
        if comp.type == "story":
            all_problems = db.query(CompetitionProblem).filter(
                CompetitionProblem.competition_id == comp_id
            ).order_by(CompetitionProblem.order).all()
            solved_ids = [s.problem_id for s in db.query(Submission).filter(
                Submission.user_id == current_user.id,
                Submission.competition_id == comp_id,
                Submission.is_correct == True
            ).all()]
            if all(ap.problem_id in solved_ids for ap in all_problems):
                participant.completed = True
                participant.finish_time = datetime.utcnow()

    db.commit()
    return {
        "correct": is_correct,
        "output": output,
        "score": participant.score,
        "completed": participant.completed,
    }

# ---------- ادمین ----------
@app.post("/api/admin/challenges", response_model=ChallengeOut)
def admin_create_challenge(data: ChallengeCreate, db: Session = Depends(get_db),
                           _: User = Depends(get_current_admin_user)):
    challenge = Challenge(**data.dict())
    db.add(challenge)
    db.commit()
    db.refresh(challenge)
    return challenge

@app.post("/api/admin/competitions", status_code=201)
def admin_create_competition(data: CompetitionCreate, db: Session = Depends(get_db),
                             _: User = Depends(get_current_admin_user)):
    comp = Competition(**data.dict())
    db.add(comp)
    db.commit()
    db.refresh(comp)
    return {"id": comp.id, "message": "مسابقه با موفقیت ساخته شد"}

import os
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

build_dir = "../frontend/build"

if os.path.isdir(build_dir):
    @app.get("/{full_path:path}")
    async def serve_react(full_path: str):
        file_path = os.path.join(build_dir, full_path)
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(build_dir, "index.html"))

    @app.get("/")
    async def root():
        return FileResponse(os.path.join(build_dir, "index.html"))
else:
    @app.get("/")
    async def root():
        return {"message": "Build folder not found. Run npm run build first."}