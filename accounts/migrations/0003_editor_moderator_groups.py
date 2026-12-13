from django.db import migrations


def configure_groups(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")
    database = schema_editor.connection.alias

    def permission(app_label, model, action):
        content_type, _ = ContentType.objects.using(database).get_or_create(app_label=app_label, model=model)
        result, _ = Permission.objects.using(database).get_or_create(
            content_type=content_type, codename=f"{action}_{model}",
            defaults={"name": f"Can {action} {model}"},
        )
        return result

    editors, _ = Group.objects.using(database).get_or_create(name="Editors")
    editors.permissions.set([
        permission(app, model, action)
        for app, model in (("movies", "movie"), ("actors", "actor"))
        for action in ("view", "add", "change", "delete")
    ])
    moderators, _ = Group.objects.using(database).get_or_create(name="Moderators")
    moderators.permissions.set([permission("movies", "review", "delete")])


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_existing_user_profiles"),
        ("movies", "0005_bookmark"),
        ("actors", "0001_initial"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]
    operations = [migrations.RunPython(configure_groups, migrations.RunPython.noop)]
