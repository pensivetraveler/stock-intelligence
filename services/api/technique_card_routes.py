"""Routes for technique sources and cards (ADR 0056 L1 + L2).

- `GET  /v1/technique-sources`                      library items tagged 매매기법 (L1)
- `POST /v1/technique-sources/preview`              fetch + recheck, what would be sent
- `POST /v1/technique-cards`                        start an extraction (the user's button);
                                                    with a card already, `mode` new_version/new_card
- `GET  /v1/technique-cards/jobs/{job_id}`          extraction state
- `GET  /v1/technique-cards`                        stored cards (summaries)
- `GET  /v1/technique-cards/{card_id}`              card, checks, resolutions, timeline
- `POST /v1/technique-cards/{card_id}/resolutions`  the user's confirm / edit / drop + answers
- `POST /v1/technique-cards/{card_id}/withdraw`     the user withdraws a card (kept, not used)
- `POST /v1/technique-cards/{card_id}/recheck`      library recheck before reuse
- `GET  /v1/technique-cards/{card_id}/draft-items`  the numbered items a draft is made from
- `POST /v1/technique-cards/{card_id}/drafts`       rules strategy draft from a ready card (L3);
                                                    `items` and `label` pick one way (ADR 0061)
- `GET  /v1/technique-cards/{card_id}/drafts`       that card's drafts
- `GET  /v1/technique-drafts/{draft_id}`            one draft with what blocks saving it
- `POST /v1/technique-drafts/{draft_id}/save`       save as a rules strategy (the user's button)
- `GET|PUT /v1/technique-settings`                  the default model (Fable, Argon or Astra)

The extraction runs in a background thread (a long source takes minutes); one at a time per
item. Error messages never carry transcript text. These documents are local to the app and
not part of the shared contracts schema yet.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any, Literal

import jsonschema
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.responses import Response

from services.api.journal_routes import ErrorResponse
from services.review.conversation import ConversationError
from services.technique_cards import strategy_draft
from services.technique_cards.extract import (
    CHOOSABLE_MODELS,
    DEFAULT_CHOICES,
    ExtractionError,
    Keys,
)
from services.technique_cards.library import LibraryError
from services.technique_cards.service import SourceWithdrawnError, TechniqueCards
from services.technique_cards.store import CardNotFoundError
from services.technique_cards.structured_schema import FRAMEWORK_SCHEMA

# A library item, or a series of items (`kl-series:<name>`, name 1-256 characters, #SIW-lib-23).
ITEM_REF = (
    r"^(?:kl://[a-z0-9][a-z0-9-]{0,62}/item/[0-9A-HJKMNP-TV-Z]{26}"
    r"|kl-series:[^\x00-\x1f\x7f]{1,256})$"
)
_CONDITION_VALIDATOR = jsonschema.Draft202012Validator(
    # v3's condition: v2's plus the field "selection" (ADR 0068), so it checks both.
    {**FRAMEWORK_SCHEMA["$defs"]["condition"], "$defs": FRAMEWORK_SCHEMA["$defs"]}
)


ModelChoice = Literal[
    "anthropic/claude-fable-5.2",
    "google/gemini-4-argon",
    "openai/gpt-6-astra",
    "claude-sonnet-5-5",
    "openai/gpt-6-luna",
]
DefaultChoice = Literal["anthropic/claude-fable-5.2", "google/gemini-4-argon", "openai/gpt-6-astra"]


class SettingsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    default_model: DefaultChoice


class ItemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())
    item_ref: str = Field(pattern=ITEM_REF)
    # The default model setting unless the user picks another model for this extraction.
    model: ModelChoice | None = None
    # Card schema: 2 (default) or 3, the strategy framework's slots (ADR 0068), not yet
    # evaluated by the gateway.
    schema_version: Literal[2, 3] | None = None


class ExtractRequest(ItemRequest):
    # When the source already has a card the user says whether this extraction is that
    # card's next version or a separate card (ADR 0056, 2026-11-23); unasked is refused.
    mode: Literal["new_version", "new_card"] | None = None
    card_id: str | None = Field(default=None, max_length=64)


class WithdrawRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    note: str = Field(default="", max_length=500)


class DraftRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())
    # "script" converts by code alone (no model, no cost); a model gets what the script left.
    model: ModelChoice | Literal["script"] | None = None
    # The card items this draft uses (numbers from draft-items); None: all (ADR 0061 §5).
    items: list[int] | None = Field(default=None, min_length=1, max_length=200)
    # The way of trading the card this draft is, as the user names it ("원펀치 0.75").
    label: str = Field(default="", max_length=80)


class SaveDraftRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    # Items the rules cannot express are left out only when the user ticks this.
    accept_unconvertible: bool = False
    # Scripted rules on a reading the source did not state (a default length) need this tick.
    confirm_assumptions: bool = False


class ConditionResolution(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["confirm", "edit", "drop"]
    condition: dict[str, Any] | None = None
    note: str = Field(default="", max_length=2_000)


class AddedCondition(BaseModel):
    """A condition the user wrote; it is theirs, not the source's."""

    model_config = ConfigDict(extra="forbid")
    field: Literal["selection", "entry", "exit"]
    text: str = Field(min_length=1, max_length=500)


class ResolutionsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1)
    conditions: dict[str, ConditionResolution] = Field(default_factory=dict)
    ambiguities: dict[str, str] = Field(default_factory=dict)
    added: list[AddedCondition] = Field(default_factory=list, max_length=20)


def _summary(row: dict[str, Any]) -> dict[str, Any]:
    return {
        key: row[key]
        for key in (
            "card_id",
            "item_ref",
            "title",
            "url",
            "version",
            "usage",
            "recheck_outcome",
            "rechecked_at",
            "withdrawn",
            "user_withdrawn_at",
            "ready",
            "blocks",
            "corrected",
            "created_at",
            "updated_at",
        )
    } | {"flags": row["checks"]["counts"]}


def register_technique_card_routes(
    application: FastAPI,
    *,
    cards: Callable[[], TechniqueCards | None],
    keys: Callable[[], Keys],
    error_response: ErrorResponse,
    start: Callable[[Callable[[], None]], None] | None = None,
    strategies: Callable[[], Any] = lambda: None,
) -> None:
    running = threading.Lock()

    def launch(work: Callable[[], None]) -> None:
        if start is not None:
            start(work)
        else:
            threading.Thread(target=work, name="technique-card", daemon=True).start()

    def unavailable(request: Request) -> JSONResponse:
        return error_response(
            request,
            503,
            "technique_library_unconfigured",
            "Set SIW_DATA_DIR, SIW_KL_ROOT, SIW_KL_TASK and SIW_KL_TAGSUBSCRIPTION to read"
            " technique sources from the knowledge library",
        )

    def library_error(request: Request, exc: LibraryError) -> JSONResponse:
        return error_response(request, 502, "technique_library_refused", str(exc))

    @application.get("/v1/technique-sources", response_model=None)
    def list_sources(request: Request, refresh: bool = False) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        try:
            sources = service.sources(refresh)
        except LibraryError as exc:
            return library_error(request, exc)
        by_item: dict[str, list[str]] = {}
        for row in service.store.list():
            if not row["user_withdrawn_at"]:  # a card the user withdrew is not counted
                by_item.setdefault(row["item_ref"], []).append(row["card_id"])
        return JSONResponse(
            {
                "kind": "technique_sources",
                "sources": [
                    s.to_json() | {"card_ids": by_item.get(s.item_ref, [])} for s in sources
                ],
            }
        )

    @application.post("/v1/technique-sources/preview", response_model=None)
    def preview(request: Request, body: ItemRequest) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        try:
            source = service.source(body.item_ref)
            if source is None:
                return error_response(
                    request, 404, "technique_source_not_found", "No current item with that tag"
                )
            return JSONResponse(
                {
                    "kind": "technique_source_preview",
                    **service.preview(source, body.model, body.schema_version),
                }
            )
        except SourceWithdrawnError as exc:
            return error_response(request, 409, "technique_source_withdrawn", str(exc))
        except LibraryError as exc:
            return library_error(request, exc)

    @application.post("/v1/technique-cards", response_model=None)
    def start_extraction(request: Request, body: ExtractRequest) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        active = service.store.active_card_ids(body.item_ref)
        if body.mode is None and active:
            return error_response(
                request,
                409,
                "technique_card_exists",
                "This source already has a card; say mode new_version (with card_id) or"
                f" new_card. Cards: {', '.join(active)}",
            )
        if body.mode == "new_version" and body.card_id not in active:
            return error_response(
                request,
                422,
                "invalid_technique_card_version",
                "new_version needs card_id of a card of this source the user has not withdrawn",
            )
        replace = body.card_id if body.mode == "new_version" else None
        with running:
            existing = service.store.running_job(body.item_ref)
            if existing is not None:
                return JSONResponse(
                    status_code=202, content={"kind": "technique_card_job", "job_id": existing}
                )
            try:
                source = service.source(body.item_ref)
            except LibraryError as exc:
                return library_error(request, exc)
            if source is None:
                return error_response(
                    request, 404, "technique_source_not_found", "No current item with that tag"
                )
            job_id = service.store.new_job(body.item_ref)
        current_keys = keys()

        def work() -> None:
            card_id, error, attempts = None, "", []
            try:
                card_id = service.extract(
                    source,
                    current_keys,
                    model=body.model,
                    replace=replace,
                    schema=body.schema_version,
                )
            except ExtractionError as exc:
                error, attempts = str(exc), exc.attempts
            except (SourceWithdrawnError, LibraryError, ValueError) as exc:
                error = str(exc)
            except Exception as exc:  # noqa: BLE001 - the job must end, and say why
                error = f"unexpected {type(exc).__name__}"
            service.store.finish_job(job_id, card_id, error, attempts)

        launch(work)
        return JSONResponse(
            status_code=202, content={"kind": "technique_card_job", "job_id": job_id}
        )

    @application.get("/v1/technique-cards/jobs/{job_id}", response_model=None)
    def job(request: Request, job_id: str) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        found = service.store.job(job_id)
        if found is None:
            return error_response(request, 404, "technique_card_job_not_found", "No such job")
        return JSONResponse({"kind": "technique_card_job", **found})

    @application.get("/v1/technique-cards", response_model=None)
    def list_cards(request: Request) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        return JSONResponse(
            {"kind": "technique_cards", "cards": [_summary(r) for r in service.store.list()]}
        )

    @application.get("/v1/technique-cards/{card_id}", response_model=None)
    def get_card(request: Request, card_id: str) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        try:
            return JSONResponse({"kind": "technique_card", **service.card(card_id)})
        except CardNotFoundError:
            return error_response(request, 404, "technique_card_not_found", "No such card")

    @application.post("/v1/technique-cards/{card_id}/withdraw", response_model=None)
    def withdraw(request: Request, card_id: str, body: WithdrawRequest) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        try:
            row = service.store.withdraw(card_id, body.note.strip())
        except CardNotFoundError:
            return error_response(request, 404, "technique_card_not_found", "No such card")
        return JSONResponse({"kind": "technique_card", **row})

    @application.post("/v1/technique-cards/{card_id}/resolutions", response_model=None)
    def resolve(request: Request, card_id: str, body: ResolutionsRequest) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        try:
            row = service.store.get(card_id)
        except CardNotFoundError:
            return error_response(request, 404, "technique_card_not_found", "No such card")
        count = len(row["card"].get("conditions") or [])
        ambiguity_count = len(row["card"].get("ambiguities") or [])
        conditions: dict[str, dict[str, Any]] = {}
        for key, resolution in body.conditions.items():
            if not key.isdigit() or int(key) >= count:
                return error_response(
                    request, 422, "invalid_technique_resolution", f"No condition {key}"
                )
            if resolution.action == "edit":
                # A saved edit comes back marked `user`; the schema checks the condition's
                # slots, and the basis is set to `user` below either way.
                checked = resolution.condition
                if isinstance(checked, dict) and checked.get("basis") == "user":
                    checked = checked | {"basis": "source"}
                errors = list(_CONDITION_VALIDATOR.iter_errors(checked))
                if resolution.condition is None or errors:
                    return error_response(
                        request,
                        422,
                        "invalid_technique_resolution",
                        f"Condition {key}: an edit needs a condition matching the card schema",
                    )
                conditions[key] = resolution.model_dump() | {
                    "condition": resolution.condition | {"basis": "user"}
                }
            else:
                conditions[key] = resolution.model_dump() | {"condition": None}
        for key, answer in body.ambiguities.items():
            if not key.isdigit() or int(key) >= ambiguity_count or len(answer) > 2_000:
                return error_response(
                    request, 422, "invalid_technique_resolution", f"No ambiguity {key}"
                )
        try:
            updated = service.store.resolve(
                card_id,
                body.version,
                conditions,
                body.ambiguities,
                [{"field": a.field, "text": a.text.strip()} for a in body.added if a.text.strip()],
            )
        except ValueError as exc:
            return error_response(request, 409, "technique_card_version_conflict", str(exc))
        return JSONResponse({"kind": "technique_card", **_summary(updated)})

    @application.post("/v1/technique-cards/{card_id}/recheck", response_model=None)
    def recheck(request: Request, card_id: str) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        try:
            return JSONResponse({"kind": "technique_card", **_summary(service.recheck(card_id))})
        except CardNotFoundError:
            return error_response(request, 404, "technique_card_not_found", "No such card")

    def draft_document(service: TechniqueCards, draft_id: str) -> dict[str, Any]:
        found = service.store.draft(draft_id)
        card = service.store.get(found["card_id"])
        result = found["result"]
        blocks = (
            []
            if result is None
            else strategy_draft.save_blocks(result, card, accept=True, confirm=True)
        )
        return {
            "kind": "technique_card_draft",
            **found,
            "save_blocks": blocks,
            "needs_accept": bool(result and result["unconvertible"]),
            "needs_confirm": bool(result and result.get("assumptions")),
        }

    @application.post("/v1/technique-cards/{card_id}/drafts", response_model=None)
    def start_draft(request: Request, card_id: str, body: DraftRequest) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        try:
            card = service.store.get(card_id)
        except CardNotFoundError:
            return error_response(request, 404, "technique_card_not_found", "No such card")
        if not card["ready"]:
            return error_response(
                request, 409, "technique_card_not_ready", "; ".join(card["blocks"])
            )
        try:
            strategy_draft.selection(strategy_draft.card_items(card), body.items)
        except ConversationError as exc:
            return error_response(request, 422, "invalid_draft_items", str(exc))
        with running:
            existing = service.store.running_draft(card_id)
            if existing is not None:
                return JSONResponse(
                    status_code=202,
                    content={"kind": "technique_card_draft_job", "draft_id": existing},
                )
            model = body.model or service.store.default_model()
            draft_id = service.store.new_draft(card_id, model)
        current_keys = keys()

        def work() -> None:
            result, error = None, ""
            try:
                result = strategy_draft.draft(
                    card, model, current_keys, chosen=body.items, label=body.label.strip()
                )
            except ConversationError as exc:
                error = str(exc)
            except Exception as exc:  # noqa: BLE001 - the draft must end, and say why
                error = f"unexpected {type(exc).__name__}"
            service.store.finish_draft(draft_id, result, error)

        launch(work)
        return JSONResponse(
            status_code=202, content={"kind": "technique_card_draft_job", "draft_id": draft_id}
        )

    @application.get("/v1/technique-cards/{card_id}/draft-items", response_model=None)
    def draft_items(request: Request, card_id: str) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        try:
            card = service.store.get(card_id)
        except CardNotFoundError:
            return error_response(request, 404, "technique_card_not_found", "No such card")
        return JSONResponse(
            {
                "kind": "technique_card_draft_items",
                "card_id": card_id,
                "card_version": card["version"],
                "items": strategy_draft.card_items(card),
            }
        )

    @application.get("/v1/technique-cards/{card_id}/drafts", response_model=None)
    def list_drafts(request: Request, card_id: str) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        return JSONResponse(
            {
                "kind": "technique_card_drafts",
                "drafts": [
                    draft_document(service, d["draft_id"]) for d in service.store.drafts(card_id)
                ],
            }
        )

    @application.get("/v1/technique-drafts/{draft_id}", response_model=None)
    def get_draft(request: Request, draft_id: str) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        try:
            return JSONResponse(draft_document(service, draft_id))
        except CardNotFoundError:
            return error_response(request, 404, "technique_draft_not_found", "No such draft")

    @application.post("/v1/technique-drafts/{draft_id}/save", response_model=None)
    def save_draft(request: Request, draft_id: str, body: SaveDraftRequest) -> Response:
        service = cards()
        store = strategies()
        if service is None:
            return unavailable(request)
        if store is None:
            return error_response(
                request, 503, "backtest_storage_unconfigured", "Set SIW_DATA_DIR to keep strategies"
            )
        try:
            found = service.store.draft(draft_id)
            card = service.store.get(found["card_id"])
        except CardNotFoundError:
            return error_response(request, 404, "technique_draft_not_found", "No such draft")
        result = found["result"]
        if result is None:
            return error_response(request, 409, "technique_draft_not_done", found["error"] or "")
        blocks = strategy_draft.save_blocks(
            result, card, body.accept_unconvertible, body.confirm_assumptions
        )
        if blocks:
            return error_response(request, 409, "technique_draft_blocked", "; ".join(blocks))
        saved = store.save_strategy(body.name, result["conversion"]["definition"])
        service.store.saved_as(draft_id, str(saved["strategy_id"]), int(saved["version"]))
        return JSONResponse(draft_document(service, draft_id))

    def settings_document(service: TechniqueCards) -> dict[str, Any]:
        return {
            "kind": "technique_settings",
            "default_model": service.store.default_model(),
            "default_reset": service.store.default_model_reset(),
            "default_choices": list(DEFAULT_CHOICES),
            "models": list(CHOOSABLE_MODELS),
        }

    @application.get("/v1/technique-settings", response_model=None)
    def get_settings(request: Request) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        return JSONResponse(settings_document(service))

    @application.put("/v1/technique-settings", response_model=None)
    def put_settings(request: Request, body: SettingsRequest) -> Response:
        service = cards()
        if service is None:
            return unavailable(request)
        service.store.set_default_model(body.default_model)
        return JSONResponse(settings_document(service))
