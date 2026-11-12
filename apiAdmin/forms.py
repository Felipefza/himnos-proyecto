from apiHimnos.models import Himnos
from django import forms


class HimnoForm(forms.ModelForm):
    class Meta:
        model  = Himnos
        fields = ["titulo", "numero"]
