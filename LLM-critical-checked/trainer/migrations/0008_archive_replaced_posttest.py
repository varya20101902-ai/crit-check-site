from django.db import migrations


def archive_replaced_test(apps, schema_editor):
    Task = apps.get_model('trainer', 'Task')
    Task.objects.filter(stage='posttest').update(stage='archive')


def restore_replaced_test(apps, schema_editor):
    Task = apps.get_model('trainer', 'Task')
    Task.objects.filter(stage='archive').update(stage='posttest')


class Migration(migrations.Migration):
    dependencies = [
        ('trainer', '0007_studysettings_posttest2_open_and_more'),
    ]

    operations = [
        migrations.RunPython(archive_replaced_test, restore_replaced_test),
    ]
