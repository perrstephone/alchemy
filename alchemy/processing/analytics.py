from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone

from alchemy.extensions import db
from alchemy.models import Activity, AnalyticsResult, MediaItem


def compute_dashboard_metrics() -> dict:
    activities = (
        Activity.query.join(MediaItem)
        .order_by(Activity.occurred_at.desc())
        .limit(500)
        .all()
    )
    by_connector = Counter(activity.connector_name for activity in activities)
    by_media_type = Counter(activity.media_item.media_type for activity in activities if activity.media_item)
    trend = defaultdict(int)
    top_titles = Counter()
    recent = []

    for activity in activities:
        day = activity.occurred_at.date().isoformat()
        trend[day] += 1
        if activity.media_item:
            top_titles[activity.media_item.title] += 1
        if len(recent) < 10:
            recent.append(
                {
                    "connector": activity.connector_name,
                    "title": activity.media_item.title if activity.media_item else "Unknown",
                    "type": activity.activity_type,
                    "occurred_at": activity.occurred_at.isoformat(),
                }
            )

    payload = {
        "total_activities": len(activities),
        "by_connector": dict(by_connector),
        "by_media_type": dict(by_media_type),
        "trend": dict(sorted(trend.items())),
        "top_titles": top_titles.most_common(10),
        "recent": recent,
    }
    _save_metric("dashboard", payload)
    return payload


def _save_metric(metric_name: str, payload: dict) -> None:
    existing = AnalyticsResult.query.filter_by(metric_name=metric_name).one_or_none()
    if existing is None:
        db.session.add(AnalyticsResult(metric_name=metric_name, payload=payload))
    else:
        existing.payload = payload
        existing.computed_at = datetime.now(timezone.utc)
    db.session.commit()

