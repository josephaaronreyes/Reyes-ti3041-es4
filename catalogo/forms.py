from django import forms
from django.contrib.auth.forms import UserCreationForm


class RegistroPersonalizadoForm(UserCreationForm):
    first_name = forms.CharField(
        label="Nombre completo",
        max_length=150,
        help_text="Escribe tu nombre y apellido.",
        widget=forms.TextInput(attrs={"class": "form-control", "autocomplete": "name"}),
    )
    email = forms.EmailField(
        label="Correo electrónico",
        help_text="Usaremos este correo para comunicarnos contigo.",
        widget=forms.EmailInput(attrs={"class": "form-control", "autocomplete": "email"}),
    )
    telefono = forms.CharField(
        label="Número de teléfono",
        required=False,
        max_length=30,
        help_text="Opcional.",
        widget=forms.TextInput(attrs={"class": "form-control", "autocomplete": "tel"}),
    )

    class Meta(UserCreationForm.Meta):
        fields = ("first_name", "email", "username")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.order_fields(("first_name", "email", "telefono", "username", "password1", "password2"))
        self.fields["username"].label = "Nombre de usuario"
        self.fields["username"].help_text = "Obligatorio. Hasta 150 caracteres; puede contener letras, números y @/./+/-/_."
        self.fields["username"].widget.attrs.update(
            {"class": "form-control", "autocomplete": "username"}
        )
        self.fields["password1"].label = "Contraseña"
        self.fields["password1"].help_text = (
            "Usa al menos 8 caracteres. No elijas una contraseña común ni formada solo por números."
        )
        self.fields["password1"].widget.attrs.update(
            {"class": "form-control", "autocomplete": "new-password"}
        )
        self.fields["password2"].label = "Confirmar contraseña"
        self.fields["password2"].help_text = "Escribe nuevamente la misma contraseña para confirmarla."
        self.fields["password2"].widget.attrs.update(
            {"class": "form-control", "autocomplete": "new-password"}
        )
        self.fields["password2"].error_messages["password_mismatch"] = (
            "Las contraseñas no coinciden."
        )
