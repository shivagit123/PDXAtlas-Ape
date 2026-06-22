import django_filters
from mutations.models import * 

from .models import Pdx
from django.db.models.functions import Length

from .models import TumorSample
from clinical.models import *


class OverviewFilter(django_filters.FilterSet):
   
    class Meta:
        model = Pdx #model name
        fields = {
            'pdx_id':['exact'],# pdx details ID

            'sample__id': ['exact'],
            'sample__patient': ['exact'],
            #'pdx_detail_id':['exact'],
            'sample__clinical__sample_site': ['icontains'],
            'sample__clinical__sample_source': ['icontains'],
            'sample__age_sample_collected': ['gte', 'lte'], #from TumorSample age_sample_collected 
            'sample__patient__psa': ['gt', 'lte'],
            'sample__clinical__gleason_score': ['gte', 'lte'],

            #'sample__clinical__tumor_volume_cc': ['gte', 'lte'],
            #mutations
            #'gene_symbol':['icontains'],

            'sample__clinical__isup_grade_group': ['gte', 'lte'],
            'sample__clinical__tumour_grade': ['exact'],
            'sample__clinical__damico_risk_classification': ['gte', 'lte'],
            'sample__clinical__treatment_prior_to_specimen_collection': ['icontains'],
            'pdx_host_type': ['icontains'],
            'pdx_graft_site': ['icontains'],
            #TODO 'gene_symbol':['icontains'],
            #TODO 'experiments_pdx_details_id':['exact']
        }

    def __init__(self, *args, **kwargs):
        super(OverviewFilter, self).__init__(*args, **kwargs)


        self.filters['sample__id'].label = 'Sample ID'
        self.filters['sample__patient'].label = 'Patient ID'
        #self.filters['pdx_detail_id'].label = 'PDX Detail ID'
        #self.filters['pdx_id'].label = 'Pdx ID'

        self.filters['sample__clinical__sample_site__icontains'].label = 'Sample Site'
        ## added placeholder
        self.filters['sample__clinical__sample_site__icontains'].field.widget.attrs.update({'placeholder': 'e.g., Brain/Prostate/Lung/Dura'})
        self.filters['sample__clinical__sample_source__icontains'].label = 'Sample Source'
        self.filters['sample__clinical__sample_source__icontains'].field.widget.attrs.update({'placeholder': 'e.g., Biopsy/Autopsy/Surgical/Radical prostatectomy'})

        #self.filters['sample__clinical__tumor_volume_cc__lte'].label = 'Primary Tumour Volume (cc) Below'

        self.filters['sample__age_sample_collected__gte'].label = 'Age Above'
        self.filters['sample__age_sample_collected__lte'].label = 'Age Below'
        self.filters['sample__patient__psa__gt'].label = 'PSA Above'
        self.filters['sample__patient__psa__lte'].label = 'PSA Below'
        self.filters['sample__clinical__gleason_score__gte'].label = 'Gleason Score Above'
        # Adding the help_text safely using the .extra dictionary
        self.filters['sample__clinical__gleason_score__gte'].extra.update(
            {'help_text': 'Minimum score for tumor pathology'}
        )

        self.filters['sample__clinical__gleason_score__lte'].label = 'Gleason Score Below'
        self.filters['sample__clinical__gleason_score__lte'].extra.update(
            {'help_text': 'Maximum score for tumor pathology'}
        )

        self.filters['sample__clinical__isup_grade_group__gte'].label = 'Grade Group Above'
        self.filters['sample__clinical__isup_grade_group__lte'].label = 'Grade Group Below'
        self.filters['sample__clinical__tumour_grade'].label = 'Tumour Grade'
        self.filters['sample__clinical__tumour_grade'].field.widget.attrs.update({'placeholder': 'e.g., pT3b/pT3bN0/pT3bN1'})
        self.filters['sample__clinical__damico_risk_classification__gte'].label = 'D\'Amico Above'
        self.filters['sample__clinical__damico_risk_classification__lte'].label = 'D\'Amico Below'
        self.filters['sample__clinical__treatment_prior_to_specimen_collection__icontains'].label = 'Prior Treatment'
        self.filters['sample__clinical__treatment_prior_to_specimen_collection__icontains'].field.widget.attrs.update({'placeholder': 'e.g., ADT/carboplatin/docetaxel/enzalutamide'})

        self.filters['pdx_host_type__icontains'].label = 'Host Type'
        # Adding the help_text safely using the .extra dictionary
        self.filters['pdx_host_type__icontains'].field.widget.attrs.update({'placeholder': 'e.g., Castrate/Testosterone supplemented'})
        self.filters['pdx_graft_site__icontains'].label = 'Graft Site'
        self.filters['pdx_graft_site__icontains'].field.widget.attrs.update({'placeholder': 'e.g., Renal/Subcutaneous'})
       # TO DO self.filters['gene_symbol__icontains'].label = 'Gene Symbol'
       # TO DO self.filters['experiments_pdx_details_id'].label = 'Sample ID'
        ''

# class CnvFilter(django_filters.FilterSet):
#     class Meta:
#         model = CnvCurated
#         fields =['gene_symbol','cnv_call']

class MutationsTypeFilter(django_filters.FilterSet):
    class Meta:
        model = Mutation
        fields ={'gene_symbol':['exact'],
        'consequence':['exact']}

    def __init__(self, *args, **kwargs):
        super(MutationFilter, self).__init__(*args, **kwargs)
        self.filters['gene_symbol'].label = 'Gene Symbol '
        self.filters['consequence'].label = 'Mutations Type'
        
      
class PDXFilter(django_filters.FilterSet):
    class Meta:
        model = Pdx
        fields =['pdx_id']
       
class PatientFilter(django_filters.FilterSet):
    class Meta:
        model = Patient
        fields =['patient_number']

class TumorSampleFilter(django_filters.FilterSet):
    class Meta:
        model = TumorSample
        fields =['id']

class PDXDetailFilter(django_filters.FilterSet):
    class Meta:
        model = Pdx
        fields ='__all__'

class MutationFilter(django_filters.FilterSet):
    experiments_pdx_details_id__pdx__pdx_id=django_filters.ModelChoiceFilter(queryset=Pdx.objects.all(),empty_label='-Select PDX ID Only-')
    experiments_pdx_details_id__pdx__sample=django_filters.ModelChoiceFilter(queryset=TumorSample.objects.all(),empty_label='-Select Sample ID Only-')
    experiments_pdx_details_id__pdx__sample__patient=django_filters.ModelChoiceFilter(queryset=Patient.objects.all(),empty_label='-Select Patient Number Only-')
   
    class Meta:
        model = Mutation
        fields=  { 
           'experiments_pdx_details_id__pdx__pdx_id':['exact'],
            'experiments_pdx_details_id__pdx__sample':['exact'],
            'experiments_pdx_details_id__pdx__sample__patient':['exact'],
  }
    
    def __init__(self, *args, **kwargs):
        super(MutationFilter, self).__init__(*args, **kwargs)
       
        self.filters['experiments_pdx_details_id__pdx__pdx_id'].label = 'PDX ID '#(e.g. 201.1A, 201.1A Cx) 
        self.filters['experiments_pdx_details_id__pdx__sample'].label = 'Tumour Sample ID '# (e.g.201.1A , 201.2A)
        self.filters['experiments_pdx_details_id__pdx__sample__patient'].label = ' Patient number  '#(e.g.201)
        
       
    def genetype(request):
        if request is None:
            return Mutation.objects.all()



    
