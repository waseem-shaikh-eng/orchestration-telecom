import asyncio
import traceback

from sqlalchemy.ext.asyncio import create_async_engine

DATABASE_URL = "postgresql+asyncpg://uga:B!N@ry1024@10.10.5.2:5432/mtu"

import asyncio


async def main():
    try:
        engine = create_async_engine(DATABASE_URL, echo=True)
        async with engine.begin() as conn:
            await conn.run_sync(lambda c: print("✅ SQLAlchemy connected successfully!"))
    except Exception as e:
        print("❌ SQLAlchemy failed:")
        traceback.print_exc()

async def test_connection():
    try:
        engine = create_async_engine(DATABASE_URL, echo=True)
        async with engine.begin() as conn:
            print("✅ Connected successfully!")
    except Exception as e:
        print("❌ Connection failed:", e)

asyncio.run(main())
asyncio.run(test_connection())
