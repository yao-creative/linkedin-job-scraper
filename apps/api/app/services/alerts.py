from app.models import Alert


class AlertService:
    def create_alert(
        self,
        db,
        *,
        alert_type: str,
        severity: str,
        channel: str,
        message: str,
        related_run_id: int | None = None,
    ) -> Alert:
        alert = Alert(
            type=alert_type,
            severity=severity,
            channel=channel,
            message=message,
            related_run_id=related_run_id,
        )
        db.add(alert)
        db.flush()
        return alert
