from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Account, Category, Transaction, User
from app.schemas import (
    Currency,
    TransactionBulkDelete,
    TransactionBulkDeleteResult,
    TransactionCreate,
    TransactionOut,
    TransactionType,
    TransactionUpdate,
)
from app.security import get_current_user

router = APIRouter(prefix="/transactions", tags=["transactions"])


def _get_owned_transaction(
    db: Session,
    transaction_id: int,
    user_id: int,
    *,
    with_category: bool = False,
) -> Transaction:
    stmt = select(Transaction).where(
        Transaction.id == transaction_id,
        Transaction.user_id == user_id,
    )
    if with_category:
        stmt = stmt.options(selectinload(Transaction.category))
    transaction = db.scalar(stmt)
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return transaction


def _validate_relations(
    db: Session,
    user_id: int,
    category_id: int | None,
    account_id: int | None,
) -> Account | None:
    if category_id is not None:
        category = db.get(Category, category_id)
        if not category or category.user_id != user_id:
            raise HTTPException(status_code=404, detail="Category not found")
    account = db.get(Account, account_id) if account_id is not None else None
    if account_id is not None and (not account or account.user_id != user_id):
        raise HTTPException(status_code=404, detail="Account not found")
    return account


def _as_money(value: Decimal | float | int) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _signed_amount(transaction_type: str, amount: Decimal | float) -> Decimal:
    value = _as_money(amount)
    return value if transaction_type == "income" else -value


def _apply_balance_delta(
    db: Session,
    user_id: int,
    account_id: int | None,
    delta: Decimal,
) -> None:
    """Apply a signed change to an owned account balance while holding a row lock."""
    if account_id is None:
        return
    account = db.scalar(
        select(Account)
        .where(Account.id == account_id, Account.user_id == user_id)
        .with_for_update()
    )
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    account.balance = _as_money(account.balance) + _as_money(delta)


@router.get("", response_model=list[TransactionOut])
def list_transactions(
    response: Response,
    search: str | None = None,
    transaction_type: TransactionType | None = Query(default=None, alias="type"),
    currency: Currency | None = None,
    category_id: int | None = None,
    account_id: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Transaction]:
    filters = [Transaction.user_id == current_user.id]

    if search:
        pattern = f"%{search}%"
        filters.append(or_(Transaction.name.ilike(pattern), Transaction.notes.ilike(pattern)))
    if transaction_type:
        filters.append(Transaction.type == transaction_type)
    if currency:
        filters.append(Transaction.currency == currency)
    if category_id is not None:
        filters.append(Transaction.category_id == category_id)
    if account_id is not None:
        filters.append(Transaction.account_id == account_id)
    if start_date:
        filters.append(Transaction.date >= datetime.combine(start_date, time.min, tzinfo=UTC))
    if end_date:
        filters.append(
            Transaction.date < datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=UTC)
        )

    total = db.scalar(select(func.count(Transaction.id)).where(*filters)) or 0
    stmt = (
        select(Transaction)
        .where(*filters)
        .options(selectinload(Transaction.category))
        .order_by(Transaction.date.desc(), Transaction.id.desc())
        .offset(offset)
        .limit(limit)
    )
    response.headers["X-Total-Count"] = str(total)
    return list(db.scalars(stmt).all())


@router.post("/bulk-delete", response_model=TransactionBulkDeleteResult)
def bulk_delete_transactions(
    payload: TransactionBulkDelete,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionBulkDeleteResult:
    ids = list(dict.fromkeys(payload.ids))
    transactions = list(
        db.scalars(
            select(Transaction)
            .where(Transaction.id.in_(ids), Transaction.user_id == current_user.id)
            .with_for_update()
        ).all()
    )
    found_ids = {transaction.id for transaction in transactions}

    for transaction in sorted(transactions, key=lambda item: (item.account_id or 0, item.id)):
        _apply_balance_delta(
            db,
            current_user.id,
            transaction.account_id,
            -_signed_amount(transaction.type, transaction.amount),
        )
        db.delete(transaction)

    db.commit()
    return TransactionBulkDeleteResult(
        deleted=len(transactions),
        missing=sorted(set(ids) - found_ids),
    )


@router.get("/{transaction_id}", response_model=TransactionOut)
def get_transaction(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Transaction:
    return _get_owned_transaction(
        db,
        transaction_id,
        current_user.id,
        with_category=True,
    )


@router.post("", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Transaction:
    data = payload.model_dump()
    account = _validate_relations(db, current_user.id, data["category_id"], data["account_id"])
    if account is not None:
        data["currency"] = account.currency
    if data["date"] is None:
        data["date"] = datetime.now(UTC)

    transaction = Transaction(user_id=current_user.id, **data)
    db.add(transaction)
    _apply_balance_delta(
        db,
        current_user.id,
        transaction.account_id,
        _signed_amount(transaction.type, transaction.amount),
    )
    db.commit()
    db.refresh(transaction)
    return transaction


@router.patch("/{transaction_id}", response_model=TransactionOut)
def update_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Transaction:
    transaction = _get_owned_transaction(db, transaction_id, current_user.id)

    previous_account_id = transaction.account_id
    previous_delta = _signed_amount(transaction.type, transaction.amount)

    data = payload.model_dump(exclude_unset=True)
    new_account = None
    if "category_id" in data or "account_id" in data:
        new_account = _validate_relations(
            db,
            current_user.id,
            data.get("category_id", transaction.category_id),
            data.get("account_id", transaction.account_id),
        )
    if data.get("date") is None:
        data.pop("date", None)

    for field, value in data.items():
        setattr(transaction, field, value)

    if "account_id" in data:
        if new_account is not None:
            transaction.currency = new_account.currency
    elif transaction.account_id is not None:
        linked_account = db.get(Account, transaction.account_id)
        if linked_account:
            transaction.currency = linked_account.currency

    # Reverse the old effect before applying the updated values.
    _apply_balance_delta(db, current_user.id, previous_account_id, -previous_delta)
    _apply_balance_delta(
        db,
        current_user.id,
        transaction.account_id,
        _signed_amount(transaction.type, transaction.amount),
    )

    db.commit()
    db.refresh(transaction)
    return transaction


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    transaction = _get_owned_transaction(db, transaction_id, current_user.id)
    _apply_balance_delta(
        db,
        current_user.id,
        transaction.account_id,
        -_signed_amount(transaction.type, transaction.amount),
    )
    db.delete(transaction)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
