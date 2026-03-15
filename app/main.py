from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from src.database import get_db, User
from src.auth import get_password_hash, verify_password, create_access_token
from src.config import settings
from src.gateway import router as gateway_router
from src.rate_limiter import RateLimiter, rate_limit_middleware
from datetime import timedelta
import redis

app = FastAPI(title="API Gateway & Auth Service")

# Setup Rate Limiter
try:
    redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
    redis_client.ping()
    app.state.rate_limiter = RateLimiter(settings.RATE_LIMIT_REQUESTS, settings.RATE_LIMIT_WINDOW, redis_client)
except Exception:
    app.state.rate_limiter = RateLimiter(settings.RATE_LIMIT_REQUESTS, settings.RATE_LIMIT_WINDOW)

@app.middleware("http")
async def add_rate_limiting(request: Request, call_next):
    # Exclude health from rate limiting
    if request.url.path != "/health":
        client_ip = request.client.host
        if not app.state.rate_limiter.check_rate_limit(client_ip):
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "Rate limit exceeded"}, status_code=429)
    return await call_next(request)

@app.post("/auth/register", status_code=201)
def register(user_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.username == user_data.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    hashed_pw = get_password_hash(user_data.password)
    new_user = User(username=user_data.username, email=f"{user_data.username}@example.com", hashed_password=hashed_pw)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User created successfully"}

@app.post("/auth/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

app.include_router(gateway_router)

@app.get("/health")
def health():
    return {"status": "healthy"}
