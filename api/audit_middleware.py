import logging
import time

from uuid import uuid4

from anyio import CancelScope, to_thread
from starlette.datastructures import MutableHeaders

from database.audit_repository import AuditRepository


logger = logging.getLogger("knowsphere.audit")


class AuditMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if (
            scope["type"] != "http"
            or not scope.get("path", "").startswith("/api/")
        ):
            await self.app(scope, receive, send)
            return

        request_id = str(uuid4())
        start_time = time.perf_counter()

        status_code = None
        response_completed = False
        request_failed = False

        scope.setdefault("state", {})

        async def send_wrapper(message):

            nonlocal status_code
            nonlocal response_completed

            if message["type"] == "http.response.start":

                status_code = message["status"]

                headers = MutableHeaders(
                    scope=message
                )

                headers["X-Request-ID"] = request_id

            await send(message)

            if (
                message["type"] == "http.response.body"
                and not message.get("more_body", False)
            ):
                response_completed = True

        try:

            await self.app(
                scope,
                receive,
                send_wrapper
            )

        except BaseException:
            request_failed = True
            raise

        finally:

            duration_ms = round(
                (time.perf_counter() - start_time) * 1000
            )

            route = scope.get("route")

            endpoint = (
                getattr(route, "path", None)
                or "unmatched_api_route"
            )

            method = scope.get("method", "OTHER")

            if method not in (
                "GET",
                "POST",
                "PUT",
                "PATCH",
                "DELETE",
                "OPTIONS",
                "HEAD"
            ):
                method = "OTHER"

            state = scope["state"]

            try:

                with CancelScope(shield=True):

                    await to_thread.run_sync(
                        AuditRepository.create,
                        request_id,
                        state.get("audit_user_id"),
                        state.get("audit_target_user_id"),
                        method,
                        endpoint,
                        status_code,
                        duration_ms,
                        response_completed and not request_failed
                    )

            except Exception:

                logger.error(
                    "Audit log persistence failed"
                )