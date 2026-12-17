import django.core.validators
import uuid
from django.db import migrations, models


def gen_uuid(apps, schema_editor):
    """Generate unique UUIDs for all existing users."""
    CustomUser = apps.get_model('users', 'CustomUser')
    for user in CustomUser.objects.all():
        user.uid = uuid.uuid4()
        user.save(update_fields=['uid'])


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0009_emailverificationtoken_pending_email'),
    ]

    operations = [
        # Step 1: Add uid field as nullable, without unique constraint
        migrations.AddField(
            model_name='customuser',
            name='uid',
            field=models.UUIDField(default=uuid.uuid4, null=True),
        ),
        # Step 2: Generate unique UUIDs for existing rows
        migrations.RunPython(gen_uuid, reverse_code=migrations.RunPython.noop),
        # Step 3: Make field non-nullable and unique
        migrations.AlterField(
            model_name='customuser',
            name='uid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
        migrations.AlterField(
            model_name='customuser',
            name='username',
            field=models.CharField(error_messages={'unique': 'Um usuário com este nome já existe.'}, max_length=30, unique=True, validators=[django.core.validators.RegexValidator(code='invalid', message='O nome de usuário pode conter letras, números, espaços e os caracteres @/./+/-/_', regex='^[\\w.@+\\- ]+$')]),
        ),
    ]
