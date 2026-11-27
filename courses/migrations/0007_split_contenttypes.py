"""Relabel content types (and thus permissions) for the models moved out of courses.

The app split moves model *state* only; table names are pinned to their legacy
``courses_*`` names so no data or foreign key is touched. Permissions follow the
model's content type, so repointing ``django_content_type.app_label`` turns
``courses.access_presence`` into ``presence.access_presence`` (etc.) in place,
keeping existing ``auth_group_permissions`` / ``user_permissions`` rows valid.
"""

from django.db import migrations

QUIZ_MODELS = [
    'question', 'questionoption', 'quiz', 'quizquestion',
    'studentprogress', 'quizattempt', 'studentanswer',
]
PRESENCE_MODELS = ['turma', 'presencesession', 'presencerecord']


def forwards(apps, schema_editor):
    ContentType = apps.get_model('contenttypes', 'ContentType')
    ContentType.objects.filter(app_label='courses', model__in=QUIZ_MODELS).update(app_label='quiz')
    ContentType.objects.filter(app_label='courses', model__in=PRESENCE_MODELS).update(app_label='presence')


def backwards(apps, schema_editor):
    ContentType = apps.get_model('contenttypes', 'ContentType')
    ContentType.objects.filter(app_label='quiz', model__in=QUIZ_MODELS).update(app_label='courses')
    ContentType.objects.filter(app_label='presence', model__in=PRESENCE_MODELS).update(app_label='courses')


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0006_remove_presencesession_turma_remove_question_course_and_more'),
        ('quiz', '0001_initial'),
        ('presence', '0001_initial'),
        ('contenttypes', '0002_remove_content_type_name'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
