"""Contrato de entrada da publicação/edição de avaliações."""

from django import forms
from .models import Review


class ReviewForm(forms.ModelForm):
    """Valide apenas rating (inteiro de 1 a 5) e comment opcional até 3.000.

    O autor e o item não pertencem ao formulário porque devem ser definidos
    pelo servidor a partir da sessão e da URL. instance preenche a edição;
    cleaned_data contém os valores tipados após is_valid().
    """
    rating = forms.TypedChoiceField(
        label="Sua nota",
        choices=[(i, f"{i} {'estrela' if i == 1 else 'estrelas'}") for i in range(1, 6)],
        coerce=int,
        widget=forms.RadioSelect,
    )

    class Meta:
        model = Review
        # Excluir user/item impede que o navegador escolha autor ou destino.
        fields = ["rating", "comment"]
        labels = {"comment": "Sua opinião"}
        widgets = {"comment": forms.Textarea(attrs={
            "rows": 5, "maxlength": 3000, "placeholder": "O que mais chamou sua atenção?"
        })}
