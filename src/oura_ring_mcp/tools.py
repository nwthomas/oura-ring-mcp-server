"""MCP tool definitions wrapping the Oura Ring API client.

Each tool is a thin async wrapper around :meth:`OuraRingClient.fetch_user_collection`.
The docstrings are the LLM-facing tool descriptions, so they are kept explicit
per tool rather than generated.
"""

from typing import Any

from mcp.server.fastmcp import FastMCP

from oura_ring_mcp.client import OuraRingClient
from oura_ring_mcp.endpoints import (
    DAILY_ACTIVITY,
    DAILY_CARDIOVASCULAR_AGE,
    DAILY_READINESS,
    DAILY_RESILIENCE,
    DAILY_SLEEP,
    DAILY_SPO2,
    DAILY_STRESS,
    ENHANCED_TAG,
    HEART_RATE,
    PERSONAL_INFO,
    SESSION,
    SLEEP,
    SLEEP_TIME,
    VO2_MAX,
    WORKOUT,
)


def register_tools(server: FastMCP, client: OuraRingClient) -> None:
    """Register every Oura Ring MCP tool on the given server."""

    @server.tool()
    async def get_multiple_daily_activity(start_date: str, end_date: str) -> dict[str, Any]:
        """Get the multiple daily activity for a given date range.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The multiple daily activity for each day in a given date range.
        """
        return await client.fetch_user_collection(
            DAILY_ACTIVITY, start_date=start_date, end_date=end_date
        )

    @server.tool()
    async def get_daily_cardiovascular_age(
        start_date: str, end_date: str
    ) -> dict[str, Any]:
        """Get the daily cardiovascular age for a given date range.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The daily cardiovascular age for each day in a given date range.
        """
        return await client.fetch_user_collection(
            DAILY_CARDIOVASCULAR_AGE, start_date=start_date, end_date=end_date
        )

    @server.tool()
    async def get_multiple_daily_readiness(
        start_date: str, end_date: str
    ) -> dict[str, Any]:
        """Get the multiple daily readiness for a given date range.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The multiple daily readiness for each day in a given date range.
        """
        return await client.fetch_user_collection(
            DAILY_READINESS, start_date=start_date, end_date=end_date
        )

    @server.tool()
    async def get_multiple_daily_resilience(
        start_date: str, end_date: str
    ) -> dict[str, Any]:
        """Get the multiple daily resilience scores for a given date range.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The multiple daily resilience scores for each day in a given date range.
        """
        return await client.fetch_user_collection(
            DAILY_RESILIENCE, start_date=start_date, end_date=end_date
        )

    @server.tool()
    async def get_multiple_daily_sleep(start_date: str, end_date: str) -> dict[str, Any]:
        """Get the multiple daily sleep values for a given date range.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The multiple daily sleep values for each day in a given date range.
        """
        return await client.fetch_user_collection(
            DAILY_SLEEP, start_date=start_date, end_date=end_date
        )

    @server.tool()
    async def get_multiple_daily_spo2(start_date: str, end_date: str) -> dict[str, Any]:
        """Get the multiple daily spO2 values for a given date range. SpO2 is the oxygen saturation in the blood.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The multiple daily spo2 values for each day in a given date range.
        """
        return await client.fetch_user_collection(
            DAILY_SPO2, start_date=start_date, end_date=end_date
        )

    @server.tool()
    async def get_multiple_daily_stress(start_date: str, end_date: str) -> dict[str, Any]:
        """Get the multiple daily stress values for a given date range.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The multiple daily stress values for each day in a given date range.
        """
        return await client.fetch_user_collection(
            DAILY_STRESS, start_date=start_date, end_date=end_date
        )

    @server.tool()
    async def get_multiple_daily_enhanced_tags(
        start_date: str, end_date: str
    ) -> dict[str, Any]:
        """Get the multiple daily enhanced tags for a given date range.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The multiple daily enhanced tags for each day in a given date range.
        """
        return await client.fetch_user_collection(
            ENHANCED_TAG, start_date=start_date, end_date=end_date
        )

    @server.tool()
    async def get_multiple_daily_heart_rate(
        start_date: str, end_date: str
    ) -> dict[str, Any]:
        """Get the multiple daily heart rate values for a given date range.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The multiple daily heart rate values for each day in a given date range.
        """
        return await client.fetch_user_collection(
            HEART_RATE, start_date=start_date, end_date=end_date
        )

    @server.tool()
    async def get_personal_information() -> dict[str, Any]:
        """Get the personal information about a user (e.g. age, email, weight, and height)."""
        return await client.fetch_user_collection(PERSONAL_INFO)

    @server.tool()
    async def get_session_routes(start_date: str, end_date: str) -> dict[str, Any]:
        """Get the session data for a given date range. A user can have multiple sessions per day.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The session routes for each day in a given date range.
        """
        return await client.fetch_user_collection(
            SESSION, start_date=start_date, end_date=end_date
        )

    @server.tool()
    async def get_sleep_routes(start_date: str, end_date: str) -> dict[str, Any]:
        """Get the sleep data for a given date range. A user can have multiple sleep periods per day.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The sleep routes for each day in a given date range.
        """
        return await client.fetch_user_collection(
            SLEEP, start_date=start_date, end_date=end_date
        )

    @server.tool()
    async def get_sleep_time(start_date: str, end_date: str) -> dict[str, Any]:
        """Get the sleep times for a given date range. This includes recommendations for the optimal bedtime window that is calculated based on sleep data.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The sleep time for each day in a given date range.
        """
        return await client.fetch_user_collection(
            SLEEP_TIME, start_date=start_date, end_date=end_date
        )

    @server.tool()
    async def get_vo2_max(start_date: str, end_date: str) -> dict[str, Any]:
        """Get the vo2 max for a given date range.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The vo2 max for each day in a given date range.
        """
        return await client.fetch_user_collection(
            VO2_MAX, start_date=start_date, end_date=end_date
        )

    @server.tool()
    async def get_workout(start_date: str, end_date: str) -> dict[str, Any]:
        """Get the workout for a given date range.

        Args:
            start_date: The start date of the date range. Must be in YYYY-MM-DD format.
            end_date: The end date of the date range. Must be in YYYY-MM-DD format.

        Returns:
            The workout for each day in a given date range.
        """
        return await client.fetch_user_collection(
            WORKOUT, start_date=start_date, end_date=end_date
        )
