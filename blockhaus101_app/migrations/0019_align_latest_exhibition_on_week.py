from datetime import datetime, time, timedelta

from django.db import migrations


def align_latest_exhibition(apps, schema_editor) -> None:
    """End the latest exhibition on the Sunday 23:59:59.999999 of the week it started.

    Exhibitions used to start at the first visit after the previous one ended. They now run
    from Monday 00:00 to Sunday 23:59:59.999999, so the cron's next one follows on Monday.
    """
    Exhibition = apps.get_model("blockhaus101_app", "Exhibition")
    latest = (
        Exhibition.objects.exclude(startdate=None)
        .exclude(enddate=None)
        .order_by("-enddate")
        .first()
    )
    if latest is None:
        return
    start = latest.startdate
    monday = datetime.combine(start.date() - timedelta(days=start.weekday()), time.min)
    latest.enddate = monday + timedelta(weeks=1, microseconds=-1)
    latest.save(update_fields=["enddate"])


class Migration(migrations.Migration):
    dependencies = [
        ("blockhaus101_app", "0018_fill_exhibitiontext_slugs"),
    ]

    operations = [
        migrations.RunPython(align_latest_exhibition, migrations.RunPython.noop),
    ]
