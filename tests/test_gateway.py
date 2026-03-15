from fastapi.testclient import TestClient
from app.main import app
from src.database import Base, engine, SessionLocal, User
import pytest
from src.auth import get_password_hash

# Use an in-memory db for tests
@pytest.fixture(scope="module", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    db.add(User(username="testuser", email="test@test.com", hashed_password=get_password_hash("password")))
    db.commit()
    yield
    Base.metadata.drop_all(bind=engine)

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200

def test_login_success():
    response = client.post("/auth/login", data={"username": "testuser", "password": "password"})
    assert response.status_code == 200
    assert "access_token" in response.json()

def test_login_fail():
    response = client.post("/auth/login", data={"username": "testuser", "password": "wrong"})
    assert response.status_code == 401

def test_proxy_unauthorized():
    response = client.get("/proxy/orders/list")
    assert response.status_code == 401

def test_rate_limiter_local_fallback():
    from src.rate_limiter import RateLimiter
    rl = RateLimiter(max_requests=2, window_seconds=10)
    assert rl.check_rate_limit("1.1.1.1") == True
    assert rl.check_rate_limit("1.1.1.1") == True
    assert rl.check_rate_limit("1.1.1.1") == False # Exceeded
