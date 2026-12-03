# Hand-written for the tap 0.6.4 floor (requires_tap = ">=0.6.4"). Depends only on this
# plugin's 0001_baseline, which itself depends on tap_grid 0001_baseline (COMPAT_FLOOR), so
# no newer tap_grid migration is pulled in.
#
# FedRAMP/rules CR26 v33 (issue #59, 2026-12-01) sends an indicator-wide `statement` beside
# `varies_by_class`, a per-class `force`, and on some indicators a top-level `force`.
# `description` (source `statement`) becomes nullable so an absent statement is stored as
# unobserved rather than ""; `force` carries the indicator-level force.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("fedramp_20x_ksi", "0001_baseline"),
    ]

    operations = [
        migrations.AddField(
            model_name="historicalksiindicator",
            name="force",
            field=models.CharField(blank=True, max_length=16, null=True),
        ),
        migrations.AddField(
            model_name="ksiindicator",
            name="force",
            field=models.CharField(blank=True, max_length=16, null=True),
        ),
        migrations.AlterField(
            model_name="historicalksiindicator",
            name="description",
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="ksiindicator",
            name="description",
            field=models.TextField(blank=True, null=True),
        ),
    ]
