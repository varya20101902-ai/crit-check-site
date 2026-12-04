import csv

from django.contrib import admin
from django.http import HttpResponse
from django.urls import path

from .models import ExamFocusLoss, Participant, StudyAAnswer, StudyBAnswer, StudySettings, Submission, Task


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
    list_display = ('anon_code', 'cohort', 'created_at', 'last_seen_at', 'submission_count', 'focus_loss_count')
    list_filter = ('cohort',)
    search_fields = ('anon_code',)
    readonly_fields = ('created_at', 'last_seen_at')

    @admin.display(description='Количество ответов')
    def submission_count(self, obj):
        return obj.submissions.count()

    @admin.display(description='Выходов со страницы теста')
    def focus_loss_count(self, obj):
        return obj.exam_focus_losses.count()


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


@admin.register(ExamFocusLoss)
class ExamFocusLossAdmin(admin.ModelAdmin):
    list_display = ('participant', 'stage', 'trigger', 'occurred_at')
    list_filter = ('stage', 'trigger', 'participant__cohort')
    search_fields = ('participant__anon_code',)
    readonly_fields = ('participant', 'stage', 'trigger', 'occurred_at')


class GroupAnswerAdmin(admin.ModelAdmin):
    list_display = ('participant', 'stage', 'question_number', 'own_answer_preview', 'selected_option', 'verdict', 'confidence', 'is_correct', 'is_complete', 'submitted_at')
    list_filter = ('stage', 'is_complete', 'participant__cohort')
    search_fields = ('participant__anon_code', 'explanation', 'own_answer', 'question_text')
    readonly_fields = tuple(field.name for field in StudyAAnswer._meta.fields if field.name != 'id')
    change_list_template = 'admin/trainer/group_answer_change_list.html'

    @admin.display(description='Собственный ответ')
    def own_answer_preview(self, obj):
        answer = obj.own_answer.strip()
        return answer if len(answer) <= 100 else f'{answer[:97]}…'

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('export-csv/', self.admin_site.admin_view(self.export_csv), name=f'{self.model._meta.app_label}_{self.model._meta.model_name}_export_csv'),
        ]
        return custom_urls + urls

    def export_csv(self, request):
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{self.model._meta.model_name}_answers.csv"'
        response.write('\ufeff')
        writer = csv.writer(response, delimiter=';')
        writer.writerow([
            'Код участника', 'Этап', 'Номер вопроса', 'Название', 'Источник', 'Вопрос', 'Ответ ИИ',
            'Собственный ответ', 'Выбранный вариант', 'Вердикт', 'Уверенность', 'Обоснование',
            'Ответ верный', 'Ответ завершён', 'Время (сек.)', 'Дата отправки',
        ])
        queryset = self.get_queryset(request).select_related('participant', 'submission')
        for answer in queryset.iterator():
            writer.writerow([
                answer.participant.anon_code, answer.stage, answer.question_number, answer.task_title,
                answer.source_text, answer.question_text, answer.ai_response_text, answer.own_answer,
                answer.selected_option, answer.verdict, answer.confidence, answer.explanation,
                answer.is_correct, answer.is_complete, answer.time_spent_seconds, answer.submitted_at,
            ])
        return response

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(StudyAAnswer)
class StudyAAnswerAdmin(GroupAnswerAdmin):
    pass


@admin.register(StudyBAnswer)
class StudyBAnswerAdmin(GroupAnswerAdmin):
    pass
