import os, time, hmac, jwt
from fastapi import Header, HTTPException
SECRET = lambda: os.getenv("JWT_SECRET", "dev-secret")
def make_token(user: str) -> str:
    return jwt.encode({"sub": user, "role": "officer", "exp": int(time.time()) + 8 * 3600}, SECRET(), "HS256")
def check_login(u: str, p: str) -> bool:
    return hmac.compare_digest(u, os.getenv("OFFICER_USER", "officer")) and hmac.compare_digest(p, os.getenv("OFFICER_PASS", "officer123"))
def require_officer(authorization: str = Header(default="")) -> str:
    """Dependency for officer-only routes (W3: use on /clusters/*)."""
    try:
        d = jwt.decode(authorization.removeprefix("Bearer "), SECRET(), ["HS256"])
        assert d.get("role") == "officer"
        return d["sub"]
    except Exception:
        raise HTTPException(401, "Officer login required")
