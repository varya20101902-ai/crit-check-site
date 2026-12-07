import csv

from django.contrib import admin
from django.http import HttpResponse
from django.urls import path
from django.utils.html import format_html, format_html_join, linebreaks

from .models import Participant, StudyAAnswerSheet, StudyBAnswerSheet, StudySettings, Submission, Task


admin.site.site_header = 'Управление исследованием'
admin.site.site_title = 'Администрирование исследования'
admin.site.index_title = 'Управление карточками и участниками'


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'stage', 'kind', 'answer_mode', 'order', 'media_type', 'is_ai_correct', 'correct_option', 'is_published')
    list_filter = ('stage', 'kind', 'answer_mode', 'media_type', 'is_ai_correct', 'is_published')
    list_editable = ('order', 'is_published')
    search_fields = ('title', 'question_text', 'ai_response_text')
    fieldsets = (
        ('Параметры карточки', {'fields': ('stage', 'kind', 'answer_mode', 'order', 'title', 'is_published')}),
        ('Содержание', {'fields': ('media_type', 'media_url', 'source_text', 'question_text', 'ai_response_text')}),
        ('Пояснения и ответы', {'fields': ('is_ai_correct', 'correct_option', 'explanation', 'checking_tips', 'highlighted_errors', 'time_limit_seconds')}),
    )


@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
    list_display = ('anon_code', 'cohort', 'created_at', 'last_seen_at', 'submission_count')
    list_filter = ('cohort',)
    search_fields = ('anon_code',)
    readonly_fields = ('created_at', 'last_seen_at')

    @admin.display(description='Количество ответов')
    def submission_count(self, obj):
        return obj.submissions.count()


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('participant', 'task', 'verdict', 'selected_option', 'confidence', 'is_correct', 'is_complete', 'time_spent_seconds', 'checked_at')
    list_filter = ('task__stage', 'is_correct', 'verdict')
    search_fields = ('participant__anon_code', 'explanation')
    readonly_fields = ('checked_at',)


@admin.register(StudySettings)
class StudySettingsAdmin(admin.ModelAdmin):
    list_display = ('posttest1_visible', 'posttest_open', 'posttest2_visible', 'posttest2_open', 'updated_at')
    fields = ('posttest1_visible', 'posttest_open', 'posttest2_visible', 'posttest2_open', 'updated_at')
    readonly_fields = ('updated_at',)

    def has_add_permission(self, request):
        return not StudySettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


class AnswerSheetAdmin(admin.ModelAdmin):
    list_display = ('participant', 'updated_at')
    list_filter = ('participant__cohort',)
    search_fields = ('participant__anon_code',)
    ordering = ('participant__anon_code',)
    list_per_page = 50
    change_list_template = 'admin/trainer/answer_sheet_change_list.html'

    def get_answer_tasks(self):
        task_data = {
            str(task['id']): {
                'stage': task['stage'],
                'question_number': task['order'],
                'task_title': task['title'],
            }
            for task in Task.objects.filter(kind=Task.Kind.QUESTION).values('id', 'stage', 'order', 'title')
        }
        for answers in self.model.objects.values_list('answers', flat=True).iterator():
            for task_id, answer in answers.items():
                task_data.setdefault(task_id, answer)

        stage_order = {stage: index for index, (stage, _) in enumerate(Task.Stage.choices)}
        return sorted(
            task_data.items(),
            key=lambda pair: (
                stage_order.get(pair[1].get('stage'), len(stage_order)),
                int(pair[1].get('question_number') or 0),
                int(pair[0]),
            ),
        )

    def get_list_display(self, request):
        columns = ['participant']
        for task_id, task_info in self.get_answer_tasks():
            column = self.make_answer_column(task_id)
            stage_label = dict(Task.Stage.choices).get(task_info.get('stage'), task_info.get('stage', ''))
            column.short_description = f"{stage_label} — вопрос {task_info.get('question_number', '')}"
            column.__name__ = f'answer_question_{task_id}'
            columns.append(column)
        columns.append('updated_at')
        return tuple(columns)

    @staticmethod
    def make_answer_column(task_id):
        def answer_for_task(obj):
            answer = obj.answers.get(str(task_id), {})
            if not answer:
                return '—'
            fields = []
            display_values = (
                ('Собственный ответ', answer.get('own_answer')),
                ('Вариант', answer.get('selected_option')),
                ('Вердикт', answer.get('verdict')),
                ('Уверенность', answer.get('confidence')),
                ('Обоснование / письменный ответ', answer.get('explanation')),
            )
            for label, value in display_values:
                if value is not None and value != '':
                    fields.append((label, linebreaks(str(value))))
            return format_html_join('<br>', '<strong>{}:</strong> {}', fields) or '—'

        return answer_for_task

    def get_urls(self):
        urls = super().get_urls()
        return [
            path(
                'export-csv/',
                self.admin_site.admin_view(self.export_csv),
                name=f'{self.model._meta.app_label}_{self.model._meta.model_name}_export_csv',
            ),
        ] + urls

    def export_csv(self, request):
        queryset = self.get_queryset(request).select_related('participant')
        ordered_tasks = self.get_answer_tasks()
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{self.model._meta.model_name}_answers.csv"'
        response.write('\ufeff')
        writer = csv.writer(response, delimiter=';')
        header = ['Код участника']
        for task_id, task_info in ordered_tasks:
            task_label = (
                f"{task_info.get('stage', '')} — вопрос {task_info.get('question_number', '')} "
                f"(задание {task_info.get('task_title') or task_id})"
            )
            header.append(task_label)
        writer.writerow(header)

        for sheet in queryset.iterator():
            row = [sheet.participant.anon_code]
            for task_id, _ in ordered_tasks:
                task_answer = sheet.answers.get(task_id, {})
                answer_parts = []
                if task_answer.get('own_answer'):
                    answer_parts.append(f"Собственный ответ: {task_answer['own_answer']}")
                if task_answer.get('selected_option') is not None:
                    answer_parts.append(f"Выбранный вариант: {task_answer['selected_option']}")
                if task_answer.get('verdict') is not None:
                    answer_parts.append(f"Вердикт: {task_answer['verdict']}")
                if task_answer.get('confidence') is not None:
                    answer_parts.append(f"Уверенность: {task_answer['confidence']}")
                if task_answer.get('explanation'):
                    answer_parts.append(f"Обоснование / письменный ответ: {task_answer['explanation']}")
                if task_answer.get('is_correct') is not None:
                    answer_parts.append(f"Ответ верен: {task_answer['is_correct']}")
                row.append('\n'.join(answer_parts))
            writer.writerow(row)
        return response

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StudyAAnswerSheet)
class StudyAAnswerSheetAdmin(AnswerSheetAdmin):
    pass


@admin.register(StudyBAnswerSheet)
class StudyBAnswerSheetAdmin(AnswerSheetAdmin):
    pass
