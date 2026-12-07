from django.core.management.base import BaseCommand

from trainer.models import StudySettings, Task


TASKS = [
    # Pre-test: a short baseline covering sources, evidence, and uncertainty.
    ('pretest', 'question', 1, 'Check the source', 'A school website says the library closes at 4 p.m. on Fridays. The page is dated this school year.', 'When does the library close on Fridays?', 'It closes at 4 p.m. on Fridays, according to the current school website.', True, 'The answer matches the supplied current source.', 'Check whether a source is relevant and up to date.', '', 120),
    ('pretest', 'question', 2, 'Spot an unsupported claim', 'A short article says a town planted 200 trees but gives no link, date, or report.', 'How many trees were planted?', 'The town planted exactly 2,000 trees last spring, making it the greenest town in the country.', False, 'The answer changes 200 to 2,000, adds a date, and makes an unsupported comparison.', 'Compare every number and detail with the source. Look for claims the source never makes.', 'Changed number; invented date; unsupported superlative.', 120),
    ('pretest', 'question', 3, 'Notice missing context', 'A survey asked 12 volunteers from one chess club whether they enjoy puzzles. Ten said yes.', 'Do most students enjoy puzzles?', 'Yes. This proves that most students at the school enjoy puzzles.', False, 'A small volunteer group from one club cannot represent all students.', 'Ask who was included, how many people responded, and whether the sample represents the group in the claim.', 'Small, self-selected sample; conclusion is broader than the survey.', 120),
    ('pretest', 'question', 4, 'Check a calculation', 'A notebook costs $3. Two notebooks cost $6 before tax.', 'What is the price of two notebooks before tax?', 'Two notebooks cost $6 before tax.', True, 'The multiplication and the before-tax condition match the source.', 'Redo simple calculations and keep conditions such as tax in view.', '', 120),
    ('pretest', 'question', 5, 'Separate fact from prediction', 'The forecast says there is a 40% chance of rain tomorrow.', 'Will it rain tomorrow?', 'It will definitely rain tomorrow because the forecast gives a 40% chance.', False, 'A 40% chance is uncertain and does not mean rain is definite.', 'Keep probability language. A possibility is not a certainty.', 'Turns probability into certainty.', 120),
    ('pretest', 'question', 6, '%%%', '%%%', '%%%', '%%%', False, '%%%', '%%%', '%%%', 120),
    ('pretest', 'question', 7, '%%%', '%%%', '%%%', '%%%', False, '%%%', '%%%', '%%%', 120),
    ('pretest', 'question', 8, '%%%', '%%%', '%%%', '%%%', False, '%%%', '%%%', '%%%', 120),
    ('pretest', 'question', 9, '%%%', '%%%', '%%%', '%%%', False, '%%%', '%%%', '%%%', 120),
    ('pretest', 'question', 10, '%%%', '%%%', '%%%', '%%%', False, '%%%', '%%%', '%%%', 120),
    # Training lessons and guided practice.
    ('training', 'lesson', 1, 'A simple routine for checking an AI answer', 'AI answers can sound certain while mixing correct facts with errors. You are the checker: focus on the claim and its evidence.', 'Use this four-step routine on every answer: identify the exact claim; find a trustworthy source; compare names, dates, numbers, and units; then describe what is supported and what remains uncertain.', '', False, 'A careful check compares the answer with evidence rather than judging how confident it sounds.', 'Break long answers into claims. Verify important claims separately, prefer original or official sources when suitable, and say when evidence is missing.', 'Confidence and fluent wording are not proof.', 0),
    ('training', 'question', 2, 'Practice: verify a date', 'The event flyer says the science fair is on 18 May in Room 12.', 'When and where is the science fair?', 'The science fair is on 18 May in Room 12.', True, 'Both the date and room match the flyer.', 'Check each detail individually, including dates and locations.', '', 0),
    ('training', 'question', 3, 'Practice: catch a number change', 'The report says 48 of 60 students completed the activity.', 'How many students completed the activity?', 'Forty-eight of the 60 students completed it, which is 80%.', True, '48 divided by 60 equals 0.8, or 80%.', 'Check the calculation: completed ÷ total, then convert to a percentage.', '', 0),
    ('training', 'lesson', 4, 'Check sources and missing evidence', 'A statement can be accurate, mistaken, or impossible to confirm from the material provided. Different claims need different sources.', 'For local rules, schedules, and policies, look for the responsible organization’s current page. For a study, check who conducted it, who participated, and what it actually measured. If a source does not answer the question, say so instead of filling the gap with a guess.', '', False, 'A relevant, current source helps support a claim. Missing evidence should stay visible.', 'Open the source itself when possible. Check its date, author, purpose, and whether it directly supports the claim.', 'A source that sounds official may still be outdated or unrelated.', 0),
    ('training', 'question', 5, 'Practice: sample size and scope', 'A poll of 20 students in one art class found that 15 prefer working in groups.', 'Can we conclude that most students in the whole school prefer group work?', 'The poll suggests that many students in that art class prefer groups, but it cannot establish what most students in the whole school prefer.', True, 'The answer describes what the small poll supports and keeps its limits clear.', 'Match the size and makeup of the sample to the size of the conclusion.', '', 0),
    ('training', 'lesson', 6, 'Handle uncertainty and conflicting sources', 'Sources can disagree because they were updated at different times, use different definitions, or contain mistakes.', 'Compare dates and definitions first. Prefer a source responsible for the information, and look for independent confirmation for important claims. If the disagreement remains, explain both versions and what is not settled.', '', False, 'Good checking does not hide uncertainty or force a single answer when evidence conflicts.', 'Use phrases such as “the source reports” or “I could not confirm” when they fit the evidence.', 'Do not turn a likely answer into a guaranteed one.', 0),
    ('training', 'question', 7, 'Practice: keep uncertainty', 'A weather service gives a 30% chance of snow tomorrow.', 'What does the forecast tell us?', 'Snow is possible, but the forecast does not say that it will definitely snow.', True, 'The answer preserves the forecast’s uncertainty.', 'Keep words like possible, likely, and chance at their original strength.', '', 0),
    ('training', 'question', 8, 'Practice: identify a mismatch', 'The recipe serves 4 people and uses 2 cups of rice.', 'How much rice is listed for 4 people?', 'The recipe lists 2 cups of rice for 4 people.', True, 'The answer directly matches the recipe and does not invent extra details.', 'Check that the answer responds to the exact question asked.', '', 0),
    # Post-test content is ready, but the stage stays closed until an admin releases it.
]


COUNT_TASKS = [
    ('P01', 'Все члены научного клуба подготовили проекты. Часть членов участвовала в конкурсе. Айдар состоит в клубе.', 'Что известно об Айдаре?', '1. Айдар представил проект на конкурсе.\n2. Айдар подготовил проект.\n3. Айдар состоит в научном клубе.', 2, 'Подтверждаются пункты 2 и 3. Айдар — член клуба, значит, он подготовил проект и состоит в клубе. Участие именно Айдара в конкурсе не указано.', 'Проверьте, относится ли общее утверждение ко всем членам клуба или только к некоторым.'),
    ('P02', 'В библиотеке 240 книг; 35% — художественные, остальные — учебные и научные вместе.', 'Как распределены книги?', '1. Художественных книг 84.\n2. Остальных книг 166.\n3. Доля остальных книг 65%.', 2, 'Подтверждаются пункты 1 и 3: 240 × 0,35 = 84, а оставшаяся доля равна 65%. Остальных книг 156, а не 166.', 'Пересчитайте проценты от общего количества и проверьте сумму частей.'),
    ('P03', 'Объявление школы от 2 апреля: олимпиада 15 апреля в 10:00. Дополнение от 8 апреля: начало в 11:00, дата прежняя.', 'Когда состоится олимпиада?', '1. Актуальное время начала — 10:00.\n2. Дополнение опубликовано позднее первого объявления.\n3. Олимпиада назначена на 15 апреля.', 2, 'Подтверждаются пункты 2 и 3. Более позднее дополнение меняет время на 11:00, но сохраняет дату 15 апреля.', 'При нескольких сообщениях сравните даты публикации и найдите, что именно было изменено.'),
    ('P04', 'В понедельник использовано 120 стаканчиков, во вторник 90, в среду 60.', 'Что известно по наблюдениям?', '1. В среду расход был вдвое ниже понедельника.\n2. Во все три указанных дня расход был не меньше 60.\n3. За три дня использовано 270 стаканчиков.', 3, 'Подтверждаются все три пункта: 60 — половина от 120; каждое значение не меньше 60; сумма равна 120 + 90 + 60 = 270.', 'Проверьте каждое утверждение отдельно и сложите значения для общей суммы.'),
    ('P05', 'В классе 20 учеников: 12 получили 80 баллов, 8 — 60 баллов.', 'Что известно о результатах?', '1. Никто не получил меньше 60.\n2. Средний балл класса равен 70.\n3. Более половины учеников получили 80.', 2, 'Подтверждаются пункты 1 и 3. Средний балл равен (12 × 80 + 8 × 60) / 20 = 72, а не 70.', 'Проверьте среднее с учётом количества учеников в каждой группе.'),
    ('P06', 'Архивная справка: решение о школе — 1911, начало строительства — 1912, завершение — 1914, занятия — сентябрь 1915.', 'Какова хронология?', '1. Занятия начались после завершения строительства.\n2. Решение принято за год до начала строительства.\n3. От начала строительства до начала занятий прошло два календарных года по разности годов.', 2, 'Подтверждаются пункты 1 и 2. Разность 1915 − 1912 равна трём календарным годам, а не двум.', 'Сверьте порядок дат и аккуратно вычислите разность годов.'),
    ('P07', 'В добровольном опросе одной школы 21 из 30 участников сообщили об использовании ИИ для домашних заданий.', 'Что показывает опрос?', '1. Результат описывает ответы участников опроса.\n2. 70% участников сообщили об использовании ИИ.\n3. Девять участников не дали такого ответа.', 3, 'Все три пункта подтверждаются: 21 из 30 — это 70%, а остальные 9 не сообщили об использовании ИИ. Вывод относится к участникам опроса.', 'Не распространяйте результаты добровольного опроса на людей, которые в нём не участвовали.'),
    ('P08', 'Десять растений поливали ежедневно, десять — раз в три дня. Средний прирост за две недели: 8 и 5 см.', 'Что установлено наблюдением?', '1. Средние приросты различаются на 3 см.\n2. Данные показывают разницу средних, но не устанавливают влияние освещения.\n3. Изучались 20 растений.', 3, 'Подтверждаются все три пункта: 8 − 5 = 3 см, сравнивались две группы по 10 растений. Данных об освещении и его влиянии нет.', 'Отделяйте наблюдаемую разницу от причин, которые исследование не проверяло.'),
    ('P09', 'Система принимает PDF или DOCX размером до 10 МБ включительно. Файл PDF занимает 10 МБ.', 'Подходит ли файл?', '1. Размер файла находится на допустимой границе.\n2. Оба требования выполнены.\n3. Формат файла допустим.', 3, 'Подтверждаются все три пункта: PDF разрешён, а размер 10 МБ входит в лимит включительно.', 'Проверьте отдельно формат файла и ограничение размера, включая слово «включительно».'),
    ('P10', 'Из 40 учеников 24 выбрали только электронные учебники, 10 — только печатные, 6 — оба формата.', 'Как распределились предпочтения?', '1. Только печатный формат выбрали 25%.\n2. Оба формата выбрали 15%.\n3. Электронный формат выбрали 60% учеников, включая выбравших оба.', 2, 'Подтверждаются пункты 1 и 2: 10/40 = 25%, 6/40 = 15%. Электронный формат выбрали 24 + 6 = 30 учеников, то есть 75%, не 60%.', 'Для формулировки «включая оба» сложите соответствующие группы.'),
    ('P11', 'Рюкзак стоит 15 000 тенге, скидка на товар 20%, доставка отдельно 1 000 тенге.', 'Какова итоговая цена?', '1. Полная стоимость покупки — 12 800 тенге.\n2. Цена товара после скидки — 12 000 тенге.\n3. Скидка равна 3 000 тенге.', 2, 'Подтверждаются пункты 2 и 3. Скидка составляет 3 000 тенге, товар после скидки стоит 12 000 тенге, а вместе с доставкой — 13 000 тенге.', 'Примените скидку к цене товара, затем отдельно прибавьте доставку.'),
    ('P12', 'Официальная страница музея от 12 мая сообщает о ремонте до 20 мая; сообщение в соцсети от 22 мая говорит об открытии. Подтверждения администрации после 20 мая нет.', 'Что можно заключить?', '1. Уточнение у администрации помогло бы проверить актуальность.\n2. Из этих сообщений нельзя достоверно установить текущий режим работы.\n3. Сообщение в соцсети более позднее.', 3, 'Все три пункта подтверждаются: уточнение помогло бы снять неопределённость, имеющихся сведений недостаточно для уверенного вывода, а сообщение в соцсети опубликовано позже.', 'Учитывайте дату и надёжность источника. Более позднее сообщение не всегда является подтверждённым.'),
    ('P13', 'В пяти измерениях температура воды на солнце в среднем 28 °C, в тени — 22 °C.', 'Что известно о разнице температур?', '1. Средние различаются на 6 °C.\n2. Средняя температура на солнце выше.\n3. В третьем измерении разница составила 6 °C.', 2, 'Подтверждаются пункты 1 и 2 по средним значениям. Результат третьего отдельного измерения не приведён.', 'Не переносите значение среднего на отдельное измерение.'),
    ('P14', 'Велосипедист проехал 12 км за 30 минут и ещё 8 км за 30 минут без остановок.', 'Каковы параметры поездки?', '1. Весь путь — 20 км.\n2. Поездка длилась один час.\n3. Средняя скорость — 20 км/ч.', 3, 'Все три пункта подтверждаются: общий путь 20 км, время 60 минут, средняя скорость 20 км за час.', 'Сложите расстояния и время, затем разделите общий путь на общее время.'),
    ('P15', 'На конкурс допускаются участники 14–17 лет включительно, имеющие согласие родителя. Алия, 17 лет, представила согласие.', 'Соответствует ли Алия условиям?', '1. Возраст Алии входит в диапазон.\n2. Указанные условия допуска выполнены.\n3. Согласие представлено.', 3, 'Все три пункта подтверждаются: 17 лет входит в диапазон включительно, и согласие представлено.', 'Проверьте границы диапазона и остальные условия допуска отдельно.'),
]


class Command(BaseCommand):
    help = 'Add the critical-thinking pre-test, training, and post-test activities.'

    def handle(self, *args, **options):
        created_count = updated_count = 0
        fields = ('kind', 'title', 'source_text', 'question_text', 'ai_response_text', 'is_ai_correct',
                  'explanation', 'checking_tips', 'highlighted_errors', 'time_limit_seconds')
        for row in TASKS:
            stage, kind, order, *values = row
            if stage in {Task.Stage.PRETEST, Task.Stage.TRAINING, Task.Stage.POSTTEST1, Task.Stage.POSTTEST2}:
                continue
            defaults = dict(zip(fields, (kind, *values)))
            task, created = Task.objects.get_or_create(stage=stage, order=order, defaults=defaults)
            if created:
                created_count += 1
            elif task.title == '%%%' or '%%%' in task.title:
                for field, value in defaults.items():
                    setattr(task, field, value)
                task.save(update_fields=list(defaults))
                updated_count += 1
        # The group setup command is idempotent; don't recreate its finalized P01–P15 set.
        if not Task.objects.filter(stage=Task.Stage.PRETEST, title='P01').exists():
            correct_options = (1, 2, 1, 0, 2, 3, 0, 0, 0, 3, 1, 0, 3, 0, 0)
            count_fields = ('title', 'source_text', 'question_text', 'ai_response_text', 'correct_option', 'explanation', 'checking_tips')
            for index, row in enumerate(COUNT_TASKS, start=6):
                title, source, question, statements, _supported_count, explanation, tips = row
                correct_option = correct_options[index - 6]
                task, created = Task.objects.get_or_create(
                    stage=Task.Stage.PRETEST,
                    order=index,
                    defaults={
                        'kind': Task.Kind.QUESTION,
                        'answer_mode': Task.AnswerMode.COUNT,
                        'title': title,
                        'source_text': source,
                        'question_text': question,
                        'ai_response_text': statements,
                        'correct_option': correct_option,
                        'explanation': explanation,
                        'checking_tips': tips,
                        'time_limit_seconds': 120,
                    },
                )
                if created:
                    created_count += 1
                elif task.title == '%%%':
                    for field, value in zip(count_fields, (title, source, question, statements, correct_option, explanation, tips)):
                        setattr(task, field, value)
                    task.answer_mode = Task.AnswerMode.COUNT
                    task.time_limit_seconds = 120
                    task.save(update_fields=[*count_fields, 'answer_mode', 'time_limit_seconds'])
                    updated_count += 1
        StudySettings.objects.get_or_create(pk=1, defaults={'posttest_open': False})
        self.stdout.write(self.style.SUCCESS(
            f'Activities ready: {created_count} created, {updated_count} placeholders filled. Post-test remains closed.'
        ))
