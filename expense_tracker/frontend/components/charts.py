"""Plotly chart builders. Each function returns a figure, or None when there is no data."""

from typing import Any

import plotly.graph_objects as go

from formatting import MONTH_NAMES, to_decimal

INCOME_COLOR = "#2E86AB"
EXPENSE_COLOR = "#E4572E"
NET_COLOR = "#17BEBB"
OK_COLOR = "#3BB273"
WARN_COLOR = "#F2A541"


def _number(value: Any) -> float:
    """Plotly needs floats for drawing (display only; the data itself stays exact)."""
    return float(to_decimal(value))


def _style(figure: go.Figure, title: str, height: int = 360) -> go.Figure:
    figure.update_layout(
        title=title,
        template="plotly_white",
        height=height,
        margin={"l": 10, "r": 10, "t": 50, "b": 10},
        legend={"orientation": "h", "y": -0.2},
    )
    return figure


def category_pie(items: list[dict], title: str) -> go.Figure | None:
    """Donut chart of category totals."""
    if not items:
        return None
    figure = go.Figure(
        go.Pie(
            labels=[item["category_name"] for item in items],
            values=[_number(item["amount"]) for item in items],
            hole=0.45,
            textinfo="label+percent",
            hovertemplate="%{label}<br>₹%{value:,.2f} (%{percent})<extra></extra>",
        )
    )
    figure.update_layout(showlegend=False)
    return _style(figure, title)


def monthly_expense_bar(points: list[dict], title: str = "Monthly expenses") -> go.Figure | None:
    """Bar chart of expenses for each month."""
    if not points or all(_number(point["expenses"]) == 0 for point in points):
        return None
    figure = go.Figure(
        go.Bar(
            x=[MONTH_NAMES[point["month"] - 1][:3] for point in points],
            y=[_number(point["expenses"]) for point in points],
            marker_color=EXPENSE_COLOR,
            hovertemplate="%{x}<br>₹%{y:,.2f}<extra></extra>",
        )
    )
    figure.update_yaxes(title="₹")
    return _style(figure, title)


def income_vs_expense(points: list[dict], label_key: str, title: str) -> go.Figure | None:
    """Grouped bars comparing income and expenses."""
    if not points or all(
        _number(point["income"]) == 0 and _number(point["expenses"]) == 0 for point in points
    ):
        return None
    labels = [point[label_key] for point in points]
    figure = go.Figure()
    figure.add_bar(
        x=labels,
        y=[_number(p["income"]) for p in points],
        name="Income",
        marker_color=INCOME_COLOR,
    )
    figure.add_bar(
        x=labels,
        y=[_number(p["expenses"]) for p in points],
        name="Expenses",
        marker_color=EXPENSE_COLOR,
    )
    figure.update_layout(barmode="group")
    figure.update_yaxes(title="₹")
    return _style(figure, title)


def savings_chart(points: list[dict], title: str = "Savings trend") -> go.Figure | None:
    """Monthly net savings (bars) and the running total (line)."""
    if not points or all(_number(p["net"]) == 0 for p in points):
        return None
    labels = [point["label"] for point in points]
    figure = go.Figure()
    figure.add_bar(
        x=labels, y=[_number(p["net"]) for p in points], name="Monthly", marker_color=NET_COLOR
    )
    figure.add_scatter(
        x=labels,
        y=[_number(p["cumulative"]) for p in points],
        name="Cumulative",
        mode="lines+markers",
        line={"color": INCOME_COLOR},
    )
    figure.update_yaxes(title="₹")
    return _style(figure, title)


def budget_utilization_bar(
    budgets: list[dict], title: str = "Budget utilization"
) -> go.Figure | None:
    """Horizontal bars showing how much of each budget is used, with a 100% marker."""
    if not budgets:
        return None
    names = [budget["category_name"] or "Overall" for budget in budgets]
    values = [_number(budget["utilization_percent"]) for budget in budgets]
    colors = [
        EXPENSE_COLOR if budget["is_overspent"] else WARN_COLOR if value >= 80 else OK_COLOR
        for budget, value in zip(budgets, values, strict=True)
    ]
    figure = go.Figure(
        go.Bar(
            x=values,
            y=names,
            orientation="h",
            marker_color=colors,
            text=[f"{value:.0f}%" for value in values],
            textposition="outside",
            hovertemplate="%{y}: %{x:.1f}% used<extra></extra>",
        )
    )
    figure.add_vline(x=100, line_dash="dash", line_color="gray")
    figure.update_xaxes(title="% of budget used", range=[0, max(120, max(values) + 20)])
    figure.update_yaxes(autorange="reversed")
    return _style(figure, title, height=max(200, 70 * len(names) + 80))
