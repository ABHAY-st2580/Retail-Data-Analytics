"""
Forms for Smart Retail Analytics Dashboard.
Handles dataset upload, login, and filter inputs.
"""

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import Dataset


class DatasetUploadForm(forms.ModelForm):
    """Form for uploading one or more CSV datasets."""
    
    class Meta:
        model = Dataset
        fields = ['name', 'file', 'notes']
        widgets = {
            'name':  forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Give your dataset a name…'
            }),
            'file':  forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.csv'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Optional notes…'
            }),
        }

    def clean_file(self):
        f = self.cleaned_data.get('file')
        if f:
            if not f.name.endswith('.csv'):
                raise forms.ValidationError("Only CSV files are supported.")
            if f.size > 52_428_800:  # 50 MB
                raise forms.ValidationError("File size must be under 50 MB.")
        return f


class DashboardFilterForm(forms.Form):
    """Date / region / category filter controls on the dashboard."""
    
    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    region = forms.ChoiceField(
        required=False,
        choices=[('all', 'All Regions')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    category = forms.ChoiceField(
        required=False,
        choices=[('all', 'All Categories')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    def __init__(self, *args, regions=None, categories=None, **kwargs):
        super().__init__(*args, **kwargs)
        if regions:
            self.fields['region'].choices = [('all', 'All Regions')] + \
                [(r, r) for r in sorted(regions)]
        if categories:
            self.fields['category'].choices = [('all', 'All Categories')] + \
                [(c, c) for c in sorted(categories)]


class CustomLoginForm(AuthenticationForm):
    """Styled login form."""
    
    username = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Username',
        'autofocus': True,
    }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-control',
        'placeholder': 'Password',
    }))
