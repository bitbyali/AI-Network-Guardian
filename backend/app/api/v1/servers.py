import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.core.audit import record_audit_log
from app.core.security import generate_agent_credentials
from app.db.session import get_db
from app.models.metric import ServerMetric
from app.models.reporting import ServerOutageWindow, ServerResourceMax
from app.models.server import Server
from app.models.user import User
from app.schemas.server import (
    ServerCreateRequest,
    ServerProvisionedResponse,
    ServerResponse,
)

router = APIRouter(prefix="/servers", tags=["servers"])


async def _allocate_opaque_alias(db: AsyncSession, region: str) -> str:
    count_res = await db.execute(
        select(func.count()).select_from(Server).where(Server.region == region)
    )
    seq = (count_res.scalar_one() or 0) + 1
    candidate = f"node-{region}-{seq:02d}"
    exists = await db.execute(select(Server.id).where(Server.opaque_alias == candidate))
    if exists.scalar_one_or_none() is not None:
        candidate = f"node-{region}-{secrets.token_hex(2)}"
    return candidate


@router.post(
    "",
    response_model=ServerProvisionedResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_server(
    payload: ServerCreateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> ServerProvisionedResponse:
    existing = await db.execute(select(Server.id).where(Server.slug == payload.slug))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Server with slug '{payload.slug}' already exists",
        )

    opaque_alias = await _allocate_opaque_alias(db, payload.region)
    raw_agent_token, secret_key_hash_enc = generate_agent_credentials()

    server = Server(
        slug=payload.slug,
        opaque_alias=opaque_alias,
        display_name=payload.display_name,
        endpoint_host=payload.endpoint_host,
        region=payload.region,
        vpn_type=payload.vpn_type,
        secret_key_hash_enc=secret_key_hash_enc,
        allowed_services=payload.allowed_services,
        collection_interval_sec=payload.collection_interval_sec,
        status="provisioning",
    )
    db.add(server)
    await db.flush()

    await record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="server.registered",
        target_type="server",
        target_id=str(server.id),
        details={
            "slug": server.slug,
            "opaque_alias": server.opaque_alias,
            "vpn_type": server.vpn_type,
        },
    )
    await db.commit()
    await db.refresh(server)

    return ServerProvisionedResponse(
        server=ServerResponse.model_validate(server),
        agent_token=raw_agent_token,
    )


@router.get("", response_model=list[ServerResponse])
async def list_servers(
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> list[ServerResponse]:
    result = await db.execute(select(Server).order_by(Server.created_at.desc()))
    servers = result.scalars().all()
    return [ServerResponse.model_validate(s) for s in servers]


@router.get("/{server_id}", response_model=ServerResponse)
async def get_server(
    server_id: uuid.UUID,
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> ServerResponse:
    result = await db.execute(select(Server).where(Server.id == server_id))
    server = result.scalar_one_or_none()
    if server is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")
    return ServerResponse.model_validate(server)


@router.post("/{server_id}/rotate-secret", response_model=ServerProvisionedResponse)
async def rotate_server_secret(
    server_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> ServerProvisionedResponse:
    result = await db.execute(select(Server).where(Server.id == server_id))
    server = result.scalar_one_or_none()
    if server is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")

    raw_agent_token, secret_key_hash_enc = generate_agent_credentials()
    server.secret_key_hash_enc = secret_key_hash_enc

    await record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="server.secret_rotated",
        target_type="server",
        target_id=str(server.id),
        details={"slug": server.slug},
    )
    await db.commit()
    await db.refresh(server)

    return ServerProvisionedResponse(
        server=ServerResponse.model_validate(server),
        agent_token=raw_agent_token,
    )


@router.delete("/{server_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_server(
    server_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> Response:
    result = await db.execute(select(Server).where(Server.id == server_id))
    server = result.scalar_one_or_none()
    if server is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")

    slug = server.slug
    opaque_alias = server.opaque_alias

    await db.execute(delete(ServerMetric).where(ServerMetric.server_id == server.id))
    await db.execute(delete(ServerOutageWindow).where(ServerOutageWindow.server_id == server.id))
    await db.execute(delete(ServerResourceMax).where(ServerResourceMax.server_id == server.id))
    await db.delete(server)

    await record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="server.deleted",
        target_type="server",
        target_id=str(server_id),
        details={"slug": slug, "opaque_alias": opaque_alias},
    )
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
