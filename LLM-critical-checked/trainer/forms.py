from django import forms


class CodeForm(forms.Form):
    anon_code = forms.CharField(max_length=32, label='Код участника', widget=forms.TextInput(attrs={'placeholder': 'STUDY-B001 или STUDY-A001', 'autocomplete': 'off'}))

    def clean_anon_code(self):
        return self.cleaned_data['anon_code'].strip().upper()


class AnswerForm(forms.Form):
    verdict = forms.ChoiceField(
        choices=[('true', 'Верно: ответ ИИ надёжен'), ('false', 'Ошибочно: в ответе ИИ есть ошибка')],
        widget=forms.RadioSelect,
        label='Ваш вердикт',
    )
    explanation = forms.CharField(required=False, label='Почему вы так решили?', widget=forms.Textarea(attrs={'rows': 4, 'placeholder': 'Объясните свой выбор.'}))
    time_spent_seconds = forms.IntegerField(widget=forms.HiddenInput, min_value=0, initial=0)


class CountAnswerForm(forms.Form):
    selected_option = forms.ChoiceField(
        choices=[
            ('1', '1 — Утверждение 1 необоснованно'),
            ('2', '2 — Утверждение 2 необоснованно'),
            ('3', '3 — Утверждение 3 необоснованно'),
            ('0', '0 — Все три утверждения обоснованы'),
        ],
        widget=forms.RadioSelect,
        label='Выберите вердикт',
    )
    explanation = forms.CharField(
        required=True,
        label='Обоснование',
        widget=forms.Textarea(attrs={'rows': 4, 'placeholder': 'Кратко объясните свой выбор.'}),
    )
    confidence = forms.ChoiceField(
        choices=[('1', '1 — 50%'), ('2', '2 — 60%'), ('3', '3 — 75%'), ('4', '4 — 90%'), ('5', '5 — 100%')],
        widget=forms.RadioSelect,
        label='Уверенность в вердикте (есть ошибка / нет ошибки)',
    )
    time_spent_seconds = forms.IntegerField(widget=forms.HiddenInput, min_value=0, initial=0)


class OwnAnswerForm(forms.Form):
    own_answer = forms.CharField(
        required=True,
        label='Ваш ответ на вопрос',
        widget=forms.Textarea(attrs={'rows': 4, 'placeholder': 'Сначала запишите свой ответ.'}),
    )
    time_spent_seconds = forms.IntegerField(widget=forms.HiddenInput, min_value=0, initial=0)
