import asyncio
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Awaitable, Callable, Optional

from sqlalchemy import text

from backend.app.core.db import async_session
from backend.app.core.logging import get_logger

logger = get_logger(__name__)


class ServiceStatus(str, Enum):
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"
    STARTING = "starting"


class HealthCheck:
    def __init__(self) -> None:
        self._services: dict[str, ServiceStatus] = {}
        self._check_functions: dict[str, Callable[[], Awaitable[bool]]] = {}
        self._dependencies: dict[str, set[str]] = {}
        self._lock = asyncio.Lock()

        self._cache_duration = timedelta(seconds=25)
        self._cached_status: Optional[dict[str, Any]] = None
        self._last_check_time: Optional[datetime] = None

    def add_service(
        self,
        service_name: str,
        check_function: Callable[[], Awaitable[bool]],
        depends_on: list[str] | None = None,
    ) -> None:
        self._services[service_name] = ServiceStatus.STARTING
        self._check_functions[service_name] = check_function
        if depends_on:
            self._dependencies[service_name] = set(depends_on)

    async def check_database(self) -> bool:
        try:
            async with async_session() as session:
                await session.execute(text("SELECT 1"))
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False

    async def check_service_health(self, service_name: str) -> ServiceStatus:
        if service_name in self._dependencies:
            for dep in self._dependencies[service_name]:
                dep_status = await self.check_service_health(dep)
                if dep_status != ServiceStatus.HEALTHY:
                    logger.error(f"Dependency {dep} not healthy for {service_name}")
                    return ServiceStatus.DEGRADED

        check_func = self._check_functions[service_name]
        try:
            is_healthy = await check_func()
        except Exception as e:
            logger.error(f"Health check crashed for {service_name}: {e}")
            is_healthy = False

        status = ServiceStatus.HEALTHY if is_healthy else ServiceStatus.UNHEALTHY
        async with self._lock:
            self._services[service_name] = status
        return status

    async def check_all_services(self) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        if (
            self._cached_status is not None
            and self._last_check_time is not None
            and (now - self._last_check_time) < self._cache_duration
        ):
            return self._cached_status

        service_names = list(self._services.keys())
        results = await asyncio.gather(
            *(self.check_service_health(name) for name in service_names)
        )

        overall = ServiceStatus.HEALTHY
        services_report = {}
        for name, status in zip(service_names, results):
            services_report[name] = status
            if status != ServiceStatus.HEALTHY:
                overall = ServiceStatus.DEGRADED

        health_status = {
            "status": overall,
            "timestamp": now.isoformat(),
            "services": services_report,
        }

        self._cached_status = health_status
        self._last_check_time = now
        return health_status
health_checker = HealthCheck()
health_checker.add_service("database", health_checker.check_database)