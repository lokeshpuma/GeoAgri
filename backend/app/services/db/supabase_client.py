"""
Optional Supabase REST Client (PRD v4.0 §8).

- Reads SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY strictly on the backend.
- Every query explicitly filters by verified user_id (because service-role bypasses RLS).
- Gracefully reports unconfigured when env vars are missing — never fabricates storage.
"""
from __future__ import annotations

from typing import Any, Optional
import httpx

from app.core.config import get_settings


class SupabaseClient:
    def __init__(self, url: str = "", service_role_key: str = ""):
        settings = get_settings()
        self.url = (url or settings.SUPABASE_URL).rstrip("/")
        self.key = service_role_key or settings.SUPABASE_SERVICE_ROLE_KEY

    @property
    def configured(self) -> bool:
        return bool(self.url and self.key)

    def _headers(self) -> dict[str, str]:
        return {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }

    async def insert(self, table: str, row: dict[str, Any]) -> dict[str, Any]:
        if not self.configured:
            raise RuntimeError("SUPABASE_UNCONFIGURED")
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                f"{self.url}/rest/v1/{table}",
                headers=self._headers(),
                json=row,
            )
            resp.raise_for_status()
            data = resp.json()
            return data[0] if isinstance(data, list) and data else data

    async def list_for_user(self, table: str, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
        if not self.configured:
            raise RuntimeError("SUPABASE_UNCONFIGURED")
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(
                f"{self.url}/rest/v1/{table}",
                headers=self._headers(),
                params={"user_id": f"eq.{user_id}", "order": "created_at.desc", "limit": str(limit)},
            )
            resp.raise_for_status()
            return resp.json()

    async def delete_for_user(self, table: str, user_id: str, row_id: Optional[str] = None) -> int:
        if not self.configured:
            raise RuntimeError("SUPABASE_UNCONFIGURED")
        params = {"user_id": f"eq.{user_id}"}
        if row_id is not None:
            params["id"] = f"eq.{row_id}"
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.delete(
                f"{self.url}/rest/v1/{table}",
                headers=self._headers(),
                params=params,
            )
            resp.raise_for_status()
            data = resp.json()
            return len(data) if isinstance(data, list) else 0


_supabase_instance: Optional[SupabaseClient] = None


def get_supabase_client() -> SupabaseClient:
    global _supabase_instance
    if _supabase_instance is None:
        _supabase_instance = SupabaseClient()
    return _supabase_instance
