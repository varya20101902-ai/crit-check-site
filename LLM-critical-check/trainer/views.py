from functools import wraps
import re
import json

from django.contrib import messages
from django.http import HttpResponseBadRequest, HttpResponseForbidden, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import AnswerForm, CodeForm, CountAnswerForm, OwnAnswerForm
from .models import ExamFocusLoss, Participant, StudySettings, Submission, Task, sync_group_answer


STAGES = {
    Task.Stage.PRETEST,
    Task.Stage.TRAINING,
    Task.Stage.POSTTEST1,
    Task.Stage.POSTTEST2,
}
EXAM_STAGES = {Task.Stage.PRETEST, Task.Stage.POSTTEST1, Task.Stage.POSTTEST2}


def participant_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        code = request.session.get('participant_code')
        if not code:
            return redirect('trainer:code_login')
        participant = Participant.objects.filter(anon_code=code).first()
        if not participant:
            request.session.pop('participant_code', None)
            return redirect('trainer:code_login')
        participant.save(update_fields=['last_seen_at'])
        request.participant = participant
        return view(request, *args, **kwargs)

    return wrapped


def code_login(request):
    if request.session.get('participant_code'):
        return redirect('trainer:instructions')

    form = CodeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        code = form.cleaned_data['anon_code']
        if re.fullmatch(r'STUDY-B\d+', code):
            cohort = Participant.Cohort.STUDY_B
        elif re.fullmatch(r'STUDY-A\d+', code):
            cohort = Participant.Cohort.STUDY_A
        else:
            cohort = Participant.Cohort.TRIAL
        participant, created = Participant.objects.get_or_create(
            anon_code=code,
            defaults={'cohort': cohort},
        )
        if participant.cohort != cohort:
            participant.cohort = cohort
            participant.save(update_fields=['cohort'])
        request.session['participant_code'] = participant.anon_code
        if created:
            messages.success(request, 'Ваш профиль участника готов.')
        return redirect('trainer:instructions')
    return render(request, 'trainer/login.html', {'form': form})


@participant_required
def logout_code(request):
    request.session.pop('participant_code', None)
    return redirect('trainer:code_login')


@participant_required
def instructions(request):
    return render(request, 'trainer/instructions.html')


@participant_required
def home(request):
    cards = []
    pretest_total = Task.objects.filter(stage=Task.Stage.PRETEST, is_published=True).count()
    pretest_completed = Submission.objects.filter(
        participant=request.participant, task__stage=Task.Stage.PRETEST, task__is_published=True, is_complete=True
    ).count()
    pretest_done = pretest_total > 0 and pretest_completed >= pretest_total
    settings = StudySettings.objects.first()
    posttest_visibility = {
        Task.Stage.POSTTEST1: bool(settings and settings.posttest1_visible),
        Task.Stage.POSTTEST2: bool(settings and settings.posttest2_visible),
    }
    posttest_access = {
        Task.Stage.POSTTEST1: bool(settings and settings.posttest_open),
        Task.Stage.POSTTEST2: bool(settings and settings.posttest2_open),
    }
    participant_stages = [
        (Task.Stage.PRETEST, Task.Stage.PRETEST.label),
        (Task.Stage.TRAINING, Task.Stage.TRAINING.label),
        (Task.Stage.POSTTEST1, Task.Stage.POSTTEST1.label),
        (Task.Stage.POSTTEST2, Task.Stage.POSTTEST2.label),
    ]
    for stage, stage_label in participant_stages:
        if stage in posttest_visibility and not posttest_visibility[stage]:
            continue
        total = Task.objects.filter(stage=stage, is_published=True).count()
        completed = Submission.objects.filter(
            participant=request.participant, task__stage=stage, task__is_published=True, is_complete=True
        ).count()
        cards.append({
            'slug': stage,
            'label': stage_label,
            'total': total,
            'completed': completed,
            'timed': stage in {Task.Stage.PRETEST, Task.Stage.POSTTEST1, Task.Stage.POSTTEST2},
            'available': stage == Task.Stage.PRETEST or (stage == Task.Stage.TRAINING and pretest_done) or (stage in posttest_access and pretest_done and posttest_access[stage] and posttest_visibility[stage]),
            'locked_reason': ('Сначала завершите входное тестирование.' if stage == Task.Stage.TRAINING and not pretest_done else
                              f'Администратор пока не открыл «{stage_label}».' if stage in posttest_access and (not pretest_done or not posttest_access[stage]) else ''),
        })
    return render(request, 'trainer/home.html', {'participant': request.participant, 'cards': cards})


@require_POST
@participant_required
def record_exam_focus_loss(request):
    participant = request.participant
    if participant.cohort not in {Participant.Cohort.STUDY_A, Participant.Cohort.STUDY_B}:
        return HttpResponseForbidden()
    try:
        payload = json.loads(request.body.decode('utf-8'))
        stage = payload.get('stage')
        trigger = payload.get('trigger')
    except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
        return HttpResponseBadRequest()

    if stage not in EXAM_STAGES or trigger not in ExamFocusLoss.Trigger.values:
        return HttpResponseBadRequest()

    if stage in {Task.Stage.POSTTEST1, Task.Stage.POSTTEST2}:
        settings = StudySettings.objects.first()
        visible_field, open_field = (
            ('posttest1_visible', 'posttest_open')
            if stage == Task.Stage.POSTTEST1
            else ('posttest2_visible', 'posttest2_open')
        )
        if not settings or not getattr(settings, visible_field) or not getattr(settings, open_field):
            return HttpResponseForbidden()

    event = ExamFocusLoss.objects.create(
        participant=participant,
        stage=stage,
        trigger=trigger,
    )
    return JsonResponse({'recorded': True, 'event_id': event.pk})


@participant_required
def activity(request, stage):
    if stage not in STAGES:
        return redirect('trainer:home')

    participant = request.participant
    pretest_total = Task.objects.filter(stage=Task.Stage.PRETEST, is_published=True).count()
    pretest_done = pretest_total > 0 and Submission.objects.filter(
        participant=participant, task__stage=Task.Stage.PRETEST, task__is_published=True, is_complete=True
    ).count() >= pretest_total
    if stage == Task.Stage.TRAINING and not pretest_done:
        messages.info(request, 'Сначала завершите входное тестирование.')
        return redirect('trainer:home')
    if stage in {Task.Stage.POSTTEST1, Task.Stage.POSTTEST2}:
        settings = StudySettings.objects.first()
        release_flag = 'posttest_open' if stage == Task.Stage.POSTTEST1 else 'posttest2_open'
        visibility_flag = 'posttest1_visible' if stage == Task.Stage.POSTTEST1 else 'posttest2_visible'
        if not pretest_done or not (settings and getattr(settings, visibility_flag) and getattr(settings, release_flag)):
            messages.info(request, f'«{Task.Stage(stage).label}» пока недоступен. Дождитесь, когда администратор откроет его.')
            return redirect('trainer:home')
    tasks = Task.objects.filter(stage=stage, is_published=True)
    feedback_id = request.GET.get('feedback')
    feedback_submission = None
    if feedback_id:
        feedback_submission = Submission.objects.filter(
            participant=participant, task_id=feedback_id, task__stage=stage, is_complete=True
        ).select_related('task').first()
        if feedback_submission:
            return render(request, 'trainer/task_card.html', {
                'task': feedback_submission.task,
                'stage': stage,
                'submission': feedback_submission,
                'show_feedback': True,
                'ai_revealed': True,
                'exam_mode': stage in EXAM_STAGES and participant.cohort in {
                    Participant.Cohort.STUDY_A,
                    Participant.Cohort.STUDY_B,
                },
                'saved_own_answer': feedback_submission.own_answer,
                'completed': Submission.objects.filter(
                    participant=participant, task__stage=stage, task__is_published=True, is_complete=True
                ).count(),
                'total': tasks.count(),
            })

    answered_ids = Submission.objects.filter(
        participant=participant, task__stage=stage, is_complete=True
    ).values('task_id')
    task = tasks.exclude(id__in=answered_ids).first()
    if not task:
        return render(request, 'trainer/completed.html', {
            'stage': stage,
            'stage_label': Task.Stage(stage).label,
            'total': tasks.count(),
        })

    draft = Submission.objects.filter(participant=participant, task=task, is_complete=False).first()
    answer_first = stage == Task.Stage.TRAINING and participant.cohort == Participant.Cohort.STUDY_A

    if request.method == 'POST':
        if task.kind == Task.Kind.LESSON:
            Submission.objects.get_or_create(
                participant=participant,
                task=task,
                defaults={'time_spent_seconds': max(0, int(request.POST.get('time_spent_seconds', 0)))},
            )
            return redirect('trainer:activity', stage=stage)

        if answer_first and not draft:
            form = OwnAnswerForm(request.POST)
            if form.is_valid():
                submission = Submission.objects.create(
                    participant=participant,
                    task=task,
                    own_answer=form.cleaned_data['own_answer'],
                    time_spent_seconds=form.cleaned_data['time_spent_seconds'],
                    is_complete=False,
                )
                sync_group_answer(submission)
                return redirect('trainer:activity', stage=stage)
        else:
            form_class = CountAnswerForm if task.answer_mode == Task.AnswerMode.COUNT else AnswerForm
            form = form_class(request.POST)
            if form.is_valid():
                is_count = task.answer_mode == Task.AnswerMode.COUNT
                selected_option = int(form.cleaned_data['selected_option']) if is_count else None
                verdict = None if is_count else form.cleaned_data['verdict'] == 'true'
                submission = draft or Submission(participant=participant, task=task)
                submission.verdict = verdict
                submission.selected_option = selected_option
                submission.confidence = int(form.cleaned_data['confidence']) if is_count else None
                submission.explanation = form.cleaned_data['explanation']
                submission.time_spent_seconds += form.cleaned_data['time_spent_seconds']
                submission.is_correct = (selected_option == task.correct_option) if is_count else (verdict == task.is_ai_correct)
                submission.is_complete = True
                submission.save()
                sync_group_answer(submission)
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({'next_url': f'{request.path}?feedback={submission.task_id}'})
                return redirect(f'{request.path}?feedback={submission.task_id}')
    else:
        if answer_first and not draft:
            form = OwnAnswerForm()
        else:
            form_class = CountAnswerForm if task.answer_mode == Task.AnswerMode.COUNT else AnswerForm
            form = form_class()

    return render(request, 'trainer/task_card.html', {
        'task': task,
        'stage': stage,
        'form': form,
        'completed': Submission.objects.filter(
            participant=participant, task__stage=stage, task__is_published=True, is_complete=True
        ).count(),
        'total': tasks.count(),
        'is_timed': stage in {Task.Stage.PRETEST, Task.Stage.POSTTEST1, Task.Stage.POSTTEST2},
        'answer_first': answer_first,
        'ai_revealed': not answer_first or draft is not None,
        'saved_own_answer': draft.own_answer if draft else '',
        'exam_mode': stage in EXAM_STAGES and participant.cohort in {
            Participant.Cohort.STUDY_A,
            Participant.Cohort.STUDY_B,
        },
    })
