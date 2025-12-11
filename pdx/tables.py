import math

import django_tables2 as tables
from django_tables2 import Column, Table, A

from .models import Pdx
from mutations.models import Mutation,CnvCurated,DrugDosing


class OverviewTable(tables.Table):
    """
    OverviewTable presents an overview of the tumour samples in the database.
    For each TumourSample model, it retrieves associated Patient and Clinical model details to display.
    It is based on the pdx sample 
    """

    class Meta:
        model = Pdx
        attrs = {'class': 'table table-bordered table-responsive ','style':'white-space:nowrap;'}# table format, table-striped

        # Exclude the unwanted columns
        exclude = ('id', 'dCreated', 'dAudit')
        
        # Define the complete sequence of columns to display
        sequence = ('pdx_id', 'sample', 'patient', 'sample_site', 'sample_source', 'age_binned', 'psa', 'gleason_score', 'primary_gleason_index', 'secondary_gleason_index', 'grade_group', 'tumor_grade', 'damico', 'tumour_volume', 'treatment', 'pdx_host_type', 'pdx_graft_site')

        attrs = {'class': 'table table-bordered table-striped'}# table format
    
    sample = tables.Column(accessor='sample', verbose_name='Sample Id')
    sample = tables.TemplateColumn('<a href="{% url \'search_by_id\' %}?experiments_pdx_details_id__pdx__pdx_id=&experiments_pdx_details_id__pdx__sample={{record.sample}}&experiments_pdx_details_id__pdx__sample__patient=&submit=Search"  target="_blank">{{record.sample}}</a>')
    
    pdx_id = tables.Column(accessor='pdx_id', verbose_name='PDX Id')
    pdx_id = tables.TemplateColumn('<a href="{% url \'search_by_id\' %}?experiments_pdx_details_id__pdx__pdx_id={{record.id}}&experiments_pdx_details_id__pdx__sample=&experiments_pdx_details_id__pdx__sample__patient=&submit=Search" target="_blank">{{record.pdx_id}}</a>')
    patient = tables.Column(accessor='sample__patient', verbose_name='Patient Id')
    
    #pdx_detail_id=tables.Column(accessor='pdx_detail_id', verbose_name='PDX Detail ID')
    sample_site = tables.Column(accessor='sample__clinical__sample_site', verbose_name='Sample Site')
    sample_source = tables.Column(accessor='sample__clinical__sample_source', verbose_name='Sample Source')
    age = tables.Column(accessor='sample__age_sample_collected', visible=False)
    age_binned = tables.Column(accessor='sample__age_binned_sample_collected', verbose_name='Age Sample Collected')
    psa = tables.Column(accessor='sample__patient__psa', verbose_name='PSA at diagnosis (ng/mL)')
    gleason_score = tables.Column(accessor='sample__clinical__gleason_score', verbose_name='Gleason Score')
    primary_gleason_index = tables.Column(accessor='sample__clinical__primary_gleason_index', verbose_name='Primary Gleason Score')
    secondary_gleason_index = tables.Column(accessor='sample__clinical__secondary_gleason_index', verbose_name='Secondary Gleason Score')
    tumor_confirmed_not_tobe_mouse_EBV_origin = tables.Column(accessor='sample__tumor_confirmed_not_tobe_mouse_EBV_origin', verbose_name='Tumour Confirmed EBV origin', visible=False)
    governance_restriction_for_distribution = tables.Column(accessor='sample__governance_restriction_for_distribution', verbose_name='Governance', visible=False)
    tumor_characterization_technology = tables.Column(accessor='sample__tumor_characterization_technology', verbose_name='Tumour characterization', visible=False)
    passage_qa_performed = tables.Column(accessor='sample__passage_qa_performed', verbose_name='Passage QA', visible=False)
    pdx_model_availability = tables.Column(accessor='sample__pdx_model_availability', verbose_name='PDX Model avail', visible=False)
    host_strain_source = tables.Column(accessor='sample__host_strain_source', verbose_name='Host Strain (and Source)', visible=False)
    host_strain_immunesystem_humanised = tables.Column(accessor='sample__host_strain_immunesystem_humanised', verbose_name='Host Strain Immune system Humanised', visible=False)
    grade_group = tables.Column(accessor='sample__clinical__isup_grade_group', verbose_name='Grade Group')
    tumor_grade = tables.Column(accessor='sample__clinical__tumour_grade', verbose_name='Tumour Grade')
    damico = tables.Column(accessor='sample__clinical__damico_risk_classification', verbose_name='D\'Amico Risk Classification')
    tumour_volume = tables.Column(accessor='sample__clinical__tumour_volume_cc', verbose_name='Primary Tumour Volume (cc)')
    treatment = tables.Column(accessor='sample__clinical__treatment_prior_to_specimen_collection', verbose_name='Treatment Prior to Specimen Collection')
       
    def render_age(self, value):
        return int(math.floor(value))

   
    def __str__(self):
        return 'Sample Overview'


class MutationTable(tables.Table):
    """
    MutationTable presents an overview of the tumour samples in the database.
    For Pdx model, it retrieves associated Mutation model and PdxBiomarkers model details to display
    For each TumourSample model, it retrieves associated Patient and Clinical model details to display.
    here chromosome, position,reference, alternate,hgvsc,hgvsp has been removed by Shiva
    """

    class Meta:
        model = Mutation
        attrs = {'class': 'table table-bordered table-responsive ','style':'white-space:nowrap;'}# table format, table-striped
        fields = ('pdx_id','gene_symbol','total_read_depth','alternate_allele_frequency','consequence','exon','gnomad_af','cadd_phred','clinvar_clinsig','platform','experiment_name','referencePlatform','library_type','instrument_type')

    pdx_id= tables.Column(accessor='experiments_pdx_details__pdx__pdx_id', verbose_name='PDX ID')
    platform =tables.Column(accessor='experiments_platform__platform', verbose_name='Platform')
    referencePlatform=tables.Column(accessor='experiments_platform__reference', verbose_name='Reference')
    experiment_name= tables.Column(accessor='experiments__name',verbose_name='Experiments Name')
    library_type=tables.Column(accessor='experiments_platform__library_type', verbose_name='Library Type')
    instrument_type=tables.Column(accessor='experiments_platform__instrument_type', verbose_name='Instrument Type')
   
    def render_age(self, value):
        return int(math.floor(value))
    def __str__(self):
        return 'Mutation Overview'


class CnvTable(tables.Table):
    """
    CNV presents an overview of the CNV details  in the database.
    For experiments_platform model, it retrieves associated to experiments_platform_id
    For each experients model, it retrieves associated Pexperiments_id
    here 'chromosome','cnv_start','cnv_end' fields are hidden by shiva
    """
    class Meta:
        model = CnvCurated
        attrs = {'class': 'table table-bordered '}# table format, table-striped
        fields = ('pdx_id','gene_symbol','cnv_log2','cnv_copy','cnv_call','experiemnts_name','platform','referencePlatform')
        
    
    pdx_id= tables.Column(accessor='experiments_pdx_details__pdx__pdx_id', verbose_name='PDX ID')
    platform =tables.Column(accessor='experiments_platform__platform', verbose_name='Platform')
    referencePlatform=tables.Column(accessor='experiments_platform__reference', verbose_name='Reference genome')
    experiemnts_name= tables.Column(accessor='experiments__name',verbose_name='Experiments name')
   
    def render_age(self, value):
        return int(math.floor(value))
    def __str__(self):
        return 'Sample Overview'


class DrugDosingTable(tables.Table):
    #Drug dosing table presents an overview of the drug dosing and its responses to each pdx lines in the database.

    class Meta:
        model = DrugDosing
        attrs = {'class': 'table table-bordered table-responsive ','style':'white-space:nowrap;'}# table format, table-striped
        fields = ('pdx_id','treatment_1','treatment_1_dose','treatment_1_frequency','treatment_2','treatment_2_dose','treatment_2_frequency','response')

    pdx_id= tables.Column(accessor='drug_pdx_details__pdx__pdx_id', verbose_name='PDX ID')
    #treatment_1= tables.Column(accessor='drug_dosing_details__treatment_1',verbose_name='Treatment1')
    def render_age(self, value):
        return int(math.floor(value))
    def __str__(self):
        return 'Drug Overview'


class BrowseSamplesTable(tables.Table):
    # links = "/pdx/browseUpdate/updateData/{{record.pdx_id}}/{{record.sample}}/{{record.sample.patient}}"
    patient = tables.TemplateColumn('<a href="{% url \'browse_update_data_tab1\' record.pdx_id record.sample  %}">{{record.sample.patient}}</a>')
   
    sample = tables.TemplateColumn('<a href="{% url \'browse_update_data_tab1\' record.pdx_id record.sample  %}">{{record.sample}}</a>')
    
    pdx_id = tables.TemplateColumn('<a href="{% url \'browse_update_data_tab1\' record.pdx_id record.sample  %}">{{ record.pdx_id }}</a>')

    class Meta:
        attrs = {
            'class': 'table table-bordered table-hover table-striped',
            'id': 'browse-table'
        }  



