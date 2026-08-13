from django import forms
from crispy_forms.bootstrap import UneditableField, AccordionGroup, Accordion, InlineCheckboxes, InlineField
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column, ButtonHolder, Submit, Reset, Fieldset, Field, HTML, Div, Button
from django.forms import ModelForm
from .models import *
from pdx.models import Pdx, PdxBiomarkers


class CreateTumorSample(forms.Form):
    sample_id = forms.CharField(max_length=6)
    age_sample_collected = forms.IntegerField(required=False)
    patient = forms.CharField(max_length=6)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].disabled = True


class AddTumorSampleForm(ModelForm):
    class Meta:
        model = TumorSample
        fields = '__all__'
        exclude = ('dCreated', 'dAudit')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].disabled = True
            
        self.helper = FormHelper(self)
        self.helper.layout = Layout(
            Fieldset(
                'Sample Information (Read-Only)',
                '__all__'
            ),
        )


class AddClinicalForm(ModelForm):
    class Meta:
        model = Clinical
        fields = '__all__'
        exclude = ('sample', 'dCreated', 'dAudit')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].disabled = True
            
        self.helper = FormHelper(self)
        self.helper.layout = Layout(
            Fieldset(
                'Sample Clinical Details (Read-Only)',
                '__all__'
            ),
        )


class AddPdxForm(ModelForm):
    governance_restriction_for_distribution = forms.CharField(required=False, widget=forms.Textarea())
    
    class Meta:
        model = Pdx
        fields = '__all__'
        exclude = ('id', 'dCreated', 'dAudit')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].disabled = True
            
        self.helper = FormHelper(self)
        self.fields['pdx_id'].required = True
        self.fields['governance_restriction_for_distribution'].widget.attrs['size'] = 300
        self.helper.layout = Layout(
            Fieldset(
                'PDX Details (Read-Only)',
                '__all__'
            ),
        )


class AddPdxBiomarkersForm(ModelForm):
    class Meta:
        model = PdxBiomarkers
        fields = '__all__'
        exclude = ('id', 'dCreated', 'dAudit')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].disabled = True
            
        self.helper = FormHelper(self)
        self.helper.layout = Layout(
            Fieldset(
                'Biomarkers Details (Read-Only)',
                '__all__'
            ),
        )


# Upload details of a patient, based on patient model
class AddPatientForm(ModelForm):
    class Meta:
        model = Patient
        fields = '__all__'
        exclude = ('id', 'dCreated', 'dAudit')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].disabled = True
            
        self.helper = FormHelper()
        self.helper.form_tag = False  # set form_tag as false to render all forms within one tag
        self.helper.layout = Layout(
            Fieldset(
                'Patient Details (Read-Only)',
                '__all__'
            ),
        )
