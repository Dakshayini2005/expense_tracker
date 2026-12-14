"""Report export endpoints."""

from datetime import date

from fastapi import APIRouter, Response

from app.api.v1.deps import CurrentUser, ReportServiceDep
from app.schemas.common import ErrorResponse

router = APIRouter(
    prefix="/reports",
    tags=["Reports"],
    responses={401: {"model": ErrorResponse}},
)

CSV_TYPE = "text/csv; charset=utf-8"
EXCEL_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _filename(prefix: str, extension: str) -> str:
    return f"{prefix}_{date.today().isoformat()}.{extension}"


@router.get("/export/csv", response_class=Response, responses={200: {"content": {CSV_TYPE: {}}}})
def export_csv(
    user: CurrentUser,
    service: ReportServiceDep,
    start_date: date | None = None,
    end_date: date | None = None,
):
    """Download transactions in a date range as CSV."""
    content = service.export_csv(user.id, start_date, end_date)
    return Response(
        content=content,
        media_type=CSV_TYPE,
        headers={
            "Content-Disposition": f'attachment; filename="{_filename("transactions", "csv")}"'
        },
    )


@router.get(
    "/export/excel",
    response_class=Response,
    responses={200: {"content": {EXCEL_TYPE: {}}}},
)
def export_excel(
    user: CurrentUser,
    service: ReportServiceDep,
    start_date: date | None = None,
    end_date: date | None = None,
):
    """Download an Excel workbook: summary, transactions, category-wise and monthly sheets."""
    content = service.export_excel(user.id, start_date, end_date)
    return Response(
        content=content,
        media_type=EXCEL_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{_filename("report", "xlsx")}"'},
    )
