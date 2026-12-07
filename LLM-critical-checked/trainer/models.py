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


class AnswerSheetBase(models.Model):
    """One archive row per participant, with every task response in a JSON object."""
    participant = models.OneToOneField(Participant, on_delete=models.CASCADE, related_name='+')
    answers = models.JSONField('Ответы по вопросам', default=dict, blank=True)
    updated_at = models.DateTimeField('Последнее сохранение ответов', auto_now=True)

    class Meta:
        abstract = True


class StudyAAnswerSheet(AnswerSheetBase):
    class Meta:
        ordering = ['participant__anon_code']
        verbose_name = 'Таблица ответов группы A'
        verbose_name_plural = 'Таблица ответов группы A'


class StudyBAnswerSheet(AnswerSheetBase):
    class Meta:
        ordering = ['participant__anon_code']
        verbose_name = 'Таблица ответов группы B'
        verbose_name_plural = 'Таблица ответов группы B'


def answer_sheet_model(participant):
    return {
        Participant.Cohort.STUDY_A: StudyAAnswerSheet,
        Participant.Cohort.STUDY_B: StudyBAnswerSheet,
    }.get(participant.cohort)


def ensure_answer_sheet(participant):
    model = answer_sheet_model(participant)
    if model:
        return model.objects.get_or_create(participant=participant)[0]
    return None


def sync_submission_to_answer_sheet(submission):
    """Store or update this task's full response in the participant's single row."""
    if submission.task.kind != Task.Kind.QUESTION:
        return
    sheet = ensure_answer_sheet(submission.participant)
    if sheet is None:
        return

    task = submission.task
    sheet.answers[str(task.pk)] = {
        'stage': task.stage,
        'question_number': task.order,
        'task_title': task.title,
        'source_text': task.source_text,
        'question_text': task.question_text,
        'ai_response_text': task.ai_response_text,
        'own_answer': submission.own_answer,
        'selected_option': submission.selected_option,
        'verdict': submission.verdict,
        'confidence': submission.confidence,
        'explanation': submission.explanation,
        'is_correct': submission.is_correct,
        'is_complete': submission.is_complete,
        'time_spent_seconds': submission.time_spent_seconds,
        'submitted_at': submission.checked_at.isoformat() if submission.checked_at else '',
    }
    sheet.save(update_fields=['answers', 'updated_at'])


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
