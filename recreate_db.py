import asyncio
from app.db.session import engine
from app.db.models import Base

async def recreate_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables recreated successfully!")

if __name__ == "__main__":
    asyncio.run(recreate_tables())
