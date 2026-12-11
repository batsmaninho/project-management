"""Vue portefeuille : tous les projets (tableaux) accessibles, avec leurs indicateurs."""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.api.schemas import PortfolioProject, ProjectFields
from app.core.columns import done_label_ids
from app.core.database import get_db
from app.core.models import Board, User, Workspace, WorkspaceMember

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


def project_indicators(board: Board, today: date) -> dict:
    """Avancement calculé à partir de la première colonne statut du tableau."""
    status_col = next((c for c in board.columns if c.type == "status"), None)
    date_cols = [str(c.id) for c in board.columns if c.type == "date"]
    done_ids = done_label_ids(status_col.settings) if status_col else set()
    key = str(status_col.id) if status_col else None
    total = len(board.items)
    done = overdue = 0
    for item in board.items:
        is_done = key is not None and item.values.get(key) in done_ids
        done += is_done
        if not is_done and any(
            (v := item.values.get(k)) and v < today.isoformat() for k in date_cols
        ):
            overdue += 1
    finished = board.phase == "done"
    return {
        "items_total": total,
        "items_done": done,
        "items_overdue": overdue,
        "progress": 1.0 if finished and total == 0 else (done / total if total else 0.0),
        "late": bool(board.end_date and board.end_date < today and not finished),
    }


@router.get("", response_model=list[PortfolioProject])
def portfolio(
    workspace_id: int | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Board, Workspace.name)
        .join(Workspace, Workspace.id == Board.workspace_id)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(WorkspaceMember.user_id == user.id)
        .options(selectinload(Board.columns), selectinload(Board.items))
        .order_by(Workspace.name, Board.position)
    )
    if workspace_id is not None:
        stmt = stmt.where(Workspace.id == workspace_id)
    rows = db.execute(stmt).all()
    manager_ids = {b.manager_id for b, _ in rows if b.manager_id}
    managers = {u.id: u for u in db.scalars(select(User).where(User.id.in_(manager_ids)))}
    today = date.today()
    return [
        PortfolioProject(
            **ProjectFields.model_validate(board).model_dump(),
            id=board.id,
            name=board.name,
            workspace_id=board.workspace_id,
            workspace_name=ws_name,
            manager=managers.get(board.manager_id),
            **project_indicators(board, today),
        )
        for board, ws_name in rows
    ]
