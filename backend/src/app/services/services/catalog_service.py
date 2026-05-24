from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.service import Service

class ServicesCatalog:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all_active(self) -> list[Service]:
        result = await self.db.execute(
            select(Service).where(Service.is_active == True).order_by(Service.name)  # noqa: E712
        )
        return result.scalars().all()

    async def seed_default_services(self):
        """Seed default services if none exist."""
        result = await self.db.execute(select(Service))
        existing = result.scalars().first()
        if existing:
            return

        defaults = [
            Service(
                name="Consultation",
                description="30-minute initial consultation to discuss your needs and goals.",
                duration_minutes=30,
            ),
            Service(
                name="Demo Call",
                description="45-minute product demo with live walkthrough and Q&A.",
                duration_minutes=45,
            ),
            Service(
                name="Support Session",
                description="60-minute deep-dive support session for troubleshooting and guidance.",
                duration_minutes=60,
            ),
        ]
        for svc in defaults:
            self.db.add(svc)
        await self.db.flush()