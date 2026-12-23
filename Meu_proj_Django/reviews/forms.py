from django import forms
from .models import Review


class ReviewForm(forms.ModelForm):
    rating = forms.TypedChoiceField(
        label="Sua nota",
        choices=[(i, f"{i} {'estrela' if i == 1 else 'estrelas'}") for i in range(1, 6)],
        coerce=int,
        widget=forms.RadioSelect,
    )

    class Meta:
        model = Review
        fields = ["rating", "comment"]
        labels = {"comment": "Sua opinião"}
        widgets = {"comment": forms.Textarea(attrs={
            "rows": 5, "maxlength": 3000, "placeholder": "O que mais chamou sua atenção?"
        })}
