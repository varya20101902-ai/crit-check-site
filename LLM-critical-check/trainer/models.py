from django.db import models


class Participant(models.Model):
    class Cohort(models.TextChoices):
        STUDY_A = 'study_a', 'Группа A'
        STUDY_B = 'study_b', 'Группа B'
        TRIAL = 'trial', 'Trial'

    anon_code = models.CharField('Код участника', max_length=32, unique=True)
    cohort = models.CharField('Группа', max_length=8, choices=Cohort.choices, default=Cohort.STUDY_B)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    last_seen_at = models.DateTimeField('Последняя активность', auto_now=True)

    class Meta:
        ordering = ['anon_code']
        verbose_name = 'Участник'
        verbose_name_plural = 'Участники'

    def __str__(self):
        return self.anon_code


class Task(models.Model):
    class Stage(models.TextChoices):
        PRETEST = 'pretest', 'Входное тестирование'
        TRAINING = 'training', 'Обучение'
        POSTTEST1 = 'posttest1', 'Выходной тест 1'
        POSTTEST2 = 'posttest2', 'Выходной тест 2'
        ARCHIVE = 'archive', 'Архив'

    class Kind(models.TextChoices):
        QUESTION = 'question', 'Проверь ответ ИИ'
        LESSON = 'lesson', 'Прочитай и запомни'

    class AnswerMode(models.TextChoices):
        VERDICT = 'verdict', 'Вердикт: верно или ошибочно'
        COUNT = 'count', 'Укажи ошибочное утверждение или выбери 0'

    class MediaType(models.TextChoices):
        TEXT = 'text', 'Текст'
        VIDEO = 'video', 'Видео'
        AUDIO = 'audio', 'Аудио'

    stage = models.CharField('Этап', max_length=12, choices=Stage.choices)
    kind = models.CharField('Тип карточки', max_length=12, choices=Kind.choices, default=Kind.QUESTION)
    answer_mode = models.CharField('Формат ответа', max_length=12, choices=AnswerMode.choices, default=AnswerMode.VERDICT)
    correct_option = models.PositiveSmallIntegerField('Правильный вариант', null=True, blank=True)
    order = models.PositiveIntegerField('Порядок', default=1)
    title = models.CharField('Название', max_length=160, default='%%%')
    media_type = models.CharField('Тип медиа', max_length=8, choices=MediaType.choices, default=MediaType.TEXT)
    media_url = models.URLField('Ссылка на медиа', blank=True, help_text='Необязательная ссылка на видео или аудио.')
    source_text = models.TextField('Источник', default='%%%')
    question_text = models.TextField('Вопрос', default='%%%')
    ai_response_text = models.TextField('Ответ ИИ', default='%%%')
    is_ai_correct = models.BooleanField('Ответ ИИ верен', default=False)
    explanation = models.TextField('Пояснение', default='%%%')
    checking_tips = models.TextField('Совет по проверке', default='%%%')
    highlighted_errors = models.TextField('Ошибки, на которые нужно обратить внимание', blank=True)
    time_limit_seconds = models.PositiveIntegerField('Лимит времени в секундах', default=120, help_text='Используется только во входном и итоговом тестировании.')
    is_published = models.BooleanField('Опубликовано', default=True)

    class Meta:
        ordering = ['stage', 'order', 'id']
        constraints = [models.UniqueConstraint(fields=['stage', 'order'], name='unique_task_order_per_stage')]
        verbose_name = 'Карточка'
        verbose_name_plural = 'Карточки'

    def __str__(self):
        return f'{self.get_stage_display()} #{self.order}: {self.title}'


class Submission(models.Model):
    participant = models.ForeignKey(Participant, verbose_name='Участник', on_delete=models.CASCADE, related_name='submissions')
    task = models.ForeignKey(Task, verbose_name='Карточка', on_delete=models.CASCADE, related_name='submissions')
    verdict = models.BooleanField('Вердикт', null=True, blank=True, help_text='Отметка о том, выбрал ли участник вариант «Верно».')
    selected_option = models.PositiveSmallIntegerField('Выбранный вариант', null=True, blank=True)
    confidence = models.PositiveSmallIntegerField('Уверенность', null=True, blank=True)
    own_answer = models.TextField('Ответ участника до показа ответа ИИ', blank=True)
    is_complete = models.BooleanField('Ответ завершён', default=True)
    explanation = models.TextField('Обоснование', blank=True)
    time_spent_seconds = models.PositiveIntegerField('Время в секундах', default=0)
    is_correct = models.BooleanField('Ответ верен', null=True, blank=True)
    checked_at = models.DateTimeField('Время отправки', auto_now_add=True)

    class Meta:
        ordering = ['-checked_at']
        constraints = [models.UniqueConstraint(fields=['participant', 'task'], name='one_submission_per_task')]
        verbose_name = 'Ответ участника'
        verbose_name_plural = 'Ответы участников'

    def __str__(self):
        return f'{self.participant} / {self.task}'


class StudySettings(models.Model):
    """Переключатели доступности выходных тестов для администратора."""
    posttest1_visible = models.BooleanField(
        'Показывать выходной тест 1 участникам',
        default=False,
        help_text='Если выключено, тест не отображается участникам и недоступен по прямой ссылке.',
    )
    posttest2_visible = models.BooleanField(
        'Показывать выходной тест 2 участникам',
        default=False,
        help_text='Если выключено, тест не отображается участникам и недоступен по прямой ссылке.',
    )
    posttest_open = models.BooleanField(
        'Выходной тест 1 открыт',
        default=False,
        help_text='Разрешить участникам, завершившим входное тестирование, открыть выходной тест 1.',
    )
    posttest2_open = models.BooleanField(
        'Выходной тест 2 открыт',
        default=False,
        help_text='Разрешить участникам, завершившим входное тестирование, открыть выходной тест 2.',
    )
    updated_at = models.DateTimeField('Последнее изменение', auto_now=True)

    class Meta:
        verbose_name = 'Настройки исследования'
        verbose_name_plural = 'Настройки исследования'

    def __str__(self):
        return 'Доступ к выходным тестам'


class GroupAnswerRecord(models.Model):
    """Common fields for the separate, exportable answer tables for groups A and B."""
    participant = models.ForeignKey(Participant, on_delete=models.CASCADE, related_name='+')
    submission = models.OneToOneField(Submission, on_delete=models.CASCADE, related_name='+')
    stage = models.CharField(max_length=12)
    question_number = models.PositiveIntegerField()
    task_title = models.CharField(max_length=160)
    source_text = models.TextField()
    question_text = models.TextField()
    ai_response_text = models.TextField()
    own_answer = models.TextField(blank=True)
    verdict = models.BooleanField(null=True, blank=True)
    selected_option = models.PositiveSmallIntegerField(null=True, blank=True)
    confidence = models.PositiveSmallIntegerField(null=True, blank=True)
    explanation = models.TextField(blank=True)
    is_correct = models.BooleanField(null=True, blank=True)
    is_complete = models.BooleanField(default=True)
    time_spent_seconds = models.PositiveIntegerField(default=0)
    submitted_at = models.DateTimeField()

    class Meta:
        abstract = True


class StudyAAnswer(GroupAnswerRecord):
    class Meta:
        ordering = ['participant_id', 'stage', 'question_number']
        verbose_name = 'Ответ группы A'
        verbose_name_plural = 'Ответы группы A'


class StudyBAnswer(GroupAnswerRecord):
    class Meta:
        ordering = ['participant_id', 'stage', 'question_number']
        verbose_name = 'Ответ группы B'
        verbose_name_plural = 'Ответы группы B'


def sync_group_answer(submission):
    """Copy a participant answer to the dedicated A or B answer table."""
    participant = submission.participant
    record_model = {
        Participant.Cohort.STUDY_A: StudyAAnswer,
        Participant.Cohort.STUDY_B: StudyBAnswer,
    }.get(participant.cohort)
    if record_model is None or submission.task.kind != Task.Kind.QUESTION:
        return

    record_model.objects.update_or_create(
        submission=submission,
        defaults={
            'participant': participant,
            'stage': submission.task.stage,
            'question_number': submission.task.order,
            'task_title': submission.task.title,
            'source_text': submission.task.source_text,
            'question_text': submission.task.question_text,
            'ai_response_text': submission.task.ai_response_text,
            'own_answer': submission.own_answer,
            'verdict': submission.verdict,
            'selected_option': submission.selected_option,
            'confidence': submission.confidence,
            'explanation': submission.explanation,
            'is_correct': submission.is_correct,
            'is_complete': submission.is_complete,
            'time_spent_seconds': submission.time_spent_seconds,
            'submitted_at': submission.checked_at,
        },
    )


class ExamFocusLoss(models.Model):
    class Trigger(models.TextChoices):
        TAB_HIDDEN = 'tab_hidden', 'Вкладка стала неактивной'
        WINDOW_BLUR = 'window_blur', 'Окно потеряло фокус'

    participant = models.ForeignKey(
        Participant,
        verbose_name='Участник',
        on_delete=models.CASCADE,
        related_name='exam_focus_losses',
    )
    stage = models.CharField(
        'Тест',
        max_length=12,
        choices=[
            (Task.Stage.PRETEST, Task.Stage.PRETEST.label),
            (Task.Stage.POSTTEST1, Task.Stage.POSTTEST1.label),
            (Task.Stage.POSTTEST2, Task.Stage.POSTTEST2.label),
        ],
    )
    trigger = models.CharField('Событие', max_length=16, choices=Trigger.choices)
    occurred_at = models.DateTimeField('Время события', auto_now_add=True)

    class Meta:
        ordering = ['-occurred_at']
        verbose_name = 'Выход со страницы теста'
        verbose_name_plural = 'Выходы со страницы теста'

    def __str__(self):
        return f'{self.participant} — {self.get_stage_display()} — {self.get_trigger_display()}'
