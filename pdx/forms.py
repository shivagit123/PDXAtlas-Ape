from django import forms
from clinical.forms import *
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column, ButtonHolder, Submit, Reset, Fieldset, Field, HTML, Div
from .models import *

class OverviewFilterFormHelper(FormHelper):
    form_method = 'GET'
    layout = Layout(
        Row(
            Column('pdx_id'),
        ),
    
        Row(
            Column('sample__patient'),
            Column('sample__id'),
        ),
        Row(
            Column('sample__clinical__sample_site__icontains'),
            Column('sample__clinical__sample_source__icontains'),
        ),
        Row(
            Column('sample__clinical__treatment_prior_to_specimen_collection__icontains', css_class='col-md-9'),
            Column('sample__clinical__tumour_grade'),
        ),
         Row(
            Column('sample__age_sample_collected__gte'),
            Column('sample__age_sample_collected__lte'),
        ),
        Row(
            Column('sample__clinical__gleason_score__gte'),
            Column('sample__clinical__gleason_score__lte'),
        ),

        Row(
            Column('pdx_host_type__icontains'),
            Column('pdx_graft_site__icontains'),
        ),
        Row(
            Column(
                ButtonHolder(
                    Submit('submit', 'Search', css_class='mx-2'),
                    HTML("""<a class="btn btn-outline-primary" href="{% url 'overview' %}"> Clear </a>"""),
                    css_class='ml-3 d-flex justify-content-end',
                )
            ),
        )
    )



class MutationFilterFormHelper(FormHelper):
    form_method = 'GET'
    layout = Layout(
        
        
        Row(
            Column('experiments_pdx_details_id__pdx__pdx_id', css_class='col-md-7'),
  
        ),
        Row(
            HTML("""<p >OR</p>"""),
            css_class='justify-content-center ',
        ),

        
        Row(
            Column('experiments_pdx_details_id__pdx__sample', css_class='col-md-7'),
        ),
        Row(
            HTML("""<p >OR</p>"""),
            css_class='justify-content-center',
        ),
        Row(
            
            Column('experiments_pdx_details_id__pdx__sample__patient', css_class='col-md-7'),
           
        ),


        Row(
            Column(
                ButtonHolder(
                    Submit('submit', 'Search', css_class='text-center mx-2'),
                    HTML("""{% load django_tables2 %} 
                    <a class="btn btn-outline-primary" href="{% url 'search_by_id' %}"> Clear </a> """),
                    css_class='ml-3 d-flex justify-content-end',
                )
            ),
        )
    )


class MutationsTypeFilterFormHelper(FormHelper):
    form_method = 'GET'
    layout = Layout(
        
        
        Row(
            Column('consequence', css_class='col-md-7'),
  
        ),
        Row(
            HTML("""<p >OR</p>"""),
            css_class='justify-content-center ',
        ),

        
        Row(
            Column('gene_symbol', css_class='col-md-7'),
        ),
         
        
    )

class TumorSampleUpdateForm(AddTumorSampleForm):
    class Meta(AddTumorSampleForm.Meta):
        exclude = ('dCreated' ,'dAudit')
    
    def __init__(self, *args, **kwargs):
        super(TumorSampleUpdateForm, self).__init__(*args, **kwargs)
        self.fields['patient'].widget.attrs['readonly'] = True
        self.fields['id'].widget.attrs['readonly'] = True       
        
class ClinicalUpdateForm(AddClinicalForm):  
    sample = forms.CharField(required=True)
    class Meta(AddClinicalForm.Meta):
        exclude = ('dCreated' ,'dAudit')
    def __init__(self, *args, **kwargs):
        super(ClinicalUpdateForm, self).__init__(*args, **kwargs)
        self.fields['sample'].widget.attrs['readonly'] = True


class PdxUpdateForm(AddPdxForm):
    # sample = forms.CharField(
    #     max_length=255,  # Adjust length as needed
    #     widget=forms.TextInput(attrs={'readonly': 'readonly'})
    # )
    class Meta(AddPdxForm.Meta):
        exclude = ('id', 'dCreated' ,'dAudit')
    def __init__(self, *args, **kwargs):
        super(PdxUpdateForm, self).__init__(*args, **kwargs)
        self.fields['pdx_id'].widget.attrs['readonly'] = True
        # self.fields['sample'].widget.attrs['readonly'] = True
        self.fields['sample'].widget.attrs.update({
            'readonly': 'readonly',
            'style': 'background-color: #e9ecef; '
                     'border: 1px solid #ced4da; '
                     'color: #6c757d; '
                     'cursor: not-allowed; '
                     'pointer-events: none;'
        })
     
    def save(self, commit=True):
        instance = super().save(commit=False)
        # Ensure the 'sample' field is not changed
        if self.instance.pk:
            instance.sample = self.instance.sample

        if commit:
            instance.save()
        return instance

class PDXBioMarkerUpdateForm(AddPdxBiomarkersForm):
    class Meta(AddPdxBiomarkersForm.Meta):
        exclude =  ('id', 'dCreated' , 'dAudit')
    
    def __init__(self, *args, **kwargs):
        super(AddPdxBiomarkersForm, self).__init__(*args, **kwargs)
               
class PatientUpdateForm(AddPatientForm):
    class Meta(AddPatientForm.Meta):
        exclude = ('id', 'dCreated' ,'dAudit')
    def __init__(self, *args, **kwargs):
        super(PatientUpdateForm, self).__init__(*args, **kwargs)
        self.fields['patient_number'].widget.attrs['readonly'] = True



    

    
