from django.db import migrations, models


def migrate_data(apps, schema_editor):
    db = schema_editor.connection.alias
    fraud = apps.get_model("finsiren", "Fraud")
    message = apps.get_model("finsiren", "Message")
    analysis = apps.get_model("finsiren", "Analysis")
    detected_url = apps.get_model("finsiren", "DetectedURL")

    for row in fraud.objects.using(db).filter(code__isnull=True).iterator():
        row.code = f"scam-{row.pk}"
        row.save(using=db, update_fields=["code"])

    previous = None
    for row in message.objects.using(db).order_by("session_id", "id").iterator():
        if row.analysis is not None:
            if row.role == "user":
                source = row
            elif previous and previous.session_id == row.session_id and previous.role == "user":
                source = previous
            else:
                raise ValueError(f"Cannot identify user message for analysis on message {row.pk}")

            payload = row.analysis
            result = analysis.objects.using(db).create(
                message_id=source.pk,
                prediction=payload.get("prediction", "unknown"),
                risk_level=payload.get("risk_level", "unknown"),
                confidence=payload.get("confidence"),
                risk_score=payload.get("risk_score"),
                summary=payload.get("summary") or "",
                red_flags=payload.get("risk_factors", []),
                action_guide=payload.get("action_guide") or [],
            )
            analysis.objects.using(db).filter(pk=result.pk).update(created_at=row.created_at)
            detected_url.objects.using(db).bulk_create([
                detected_url(
                    analysis_id=result.pk,
                    url=item["url"],
                    status=item.get("status", "unknown"),
                    is_shortened=item.get("is_shortened"),
                    threat_type=item.get("threat_type") or "",
                )
                for item in payload.get("url_results", [])
            ])
        previous = row


def restore_legacy_analysis(apps, schema_editor):
    db = schema_editor.connection.alias
    message = apps.get_model("finsiren", "Message")
    analysis = apps.get_model("finsiren", "Analysis")
    for result in analysis.objects.using(db).select_related("message").iterator():
        source = result.message
        next_message = message.objects.using(db).filter(
            session_id=source.session_id, id__gt=source.id,
        ).order_by("id").first()
        target = next_message if next_message and next_message.role == "assistant" else source
        target.analysis = {
            "prediction": result.prediction,
            "risk_level": result.risk_level,
            "confidence": result.confidence,
            "risk_score": result.risk_score,
            "summary": result.summary,
            "risk_factors": result.red_flags,
            "action_guide": result.action_guide,
            "url_results": list(result.detected_urls.values(
                "url", "status", "is_shortened", "threat_type",
            )),
        }
        target.save(using=db, update_fields=["analysis"])


class Migration(migrations.Migration):
    dependencies = [("finsiren", "0003_erd_tables")]

    operations = [
        migrations.RunPython(migrate_data, restore_legacy_analysis),
        migrations.AlterField(
            model_name="fraud", name="code", field=models.CharField(max_length=30, unique=True),
        ),
        migrations.RemoveField(model_name="message", name="analysis"),
    ]
