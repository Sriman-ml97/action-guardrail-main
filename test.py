from sqlalchemy import create_engine

DATABASE_URL = "postgresql://zypher:3066@localhost:5432/guardrail"

engine = create_engine(DATABASE_URL)

with engine.connect() as conn:
    print("Connected!")