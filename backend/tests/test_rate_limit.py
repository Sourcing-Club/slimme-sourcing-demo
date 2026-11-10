"""Gedeelde limiet per externe dienst."""

import asyncio

import pytest

from app.services.rate_limit import DEFAULT_LIMIT, RateLimit, RateLimiters, ServiceLimiter
from tests.helpers import FakeTime

pytestmark = pytest.mark.anyio


async def test_requests_are_spaced_by_the_minimum_interval() -> None:
    time = FakeTime()
    limiter = ServiceLimiter("searxng", RateLimit(min_interval=3.0), clock=time.clock, sleep=time.sleep)
    starts: list[float] = []

    for _ in range(3):
        async with limiter.slot():
            starts.append(time.now)

    assert starts == [0.0, 3.0, 6.0]


async def test_no_extra_wait_when_enough_time_has_passed() -> None:
    time = FakeTime()
    limiter = ServiceLimiter("brave", RateLimit(min_interval=1.1), clock=time.clock, sleep=time.sleep)

    async with limiter.slot():
        pass
    time.now += 5.0
    async with limiter.slot():
        pass

    assert time.sleeps == []


async def test_only_max_concurrency_requests_run_at_the_same_time() -> None:
    limiter = ServiceLimiter("searxng", RateLimit(min_interval=0.0, max_concurrency=1))
    first_inside = asyncio.Event()
    release_first = asyncio.Event()
    second_entered = asyncio.Event()

    async def first() -> None:
        async with limiter.slot():
            first_inside.set()
            await release_first.wait()

    async def second() -> None:
        await first_inside.wait()
        async with limiter.slot():
            second_entered.set()

    tasks = [asyncio.create_task(first()), asyncio.create_task(second())]
    await first_inside.wait()
    await asyncio.sleep(0.01)
    assert not second_entered.is_set()  # de tweede wacht tot de eerste klaar is

    release_first.set()
    await asyncio.gather(*tasks)
    assert second_entered.is_set()


async def test_blocked_service_stays_closed_for_the_given_time() -> None:
    time = FakeTime()
    limiter = ServiceLimiter("searxng", RateLimit(min_interval=3.0), clock=time.clock, sleep=time.sleep)

    limiter.block(900)
    time.now += 600

    assert limiter.blocked_for() == 300
    time.now += 300
    assert limiter.blocked_for() == 0


def test_limiters_are_shared_per_service_and_unknown_services_get_a_default() -> None:
    limiters = RateLimiters()

    assert limiters.get("searxng") is limiters.get("searxng")
    assert limiters.get("searxng").limit.min_interval == 3.0
    assert limiters.get("onbekende-dienst").limit == DEFAULT_LIMIT
