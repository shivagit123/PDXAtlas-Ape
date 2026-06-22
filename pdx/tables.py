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
    ## Adding tooltip to the column
    psa = tables.Column(
        accessor='sample__patient__psa',
        verbose_name="PSA at diagnosis (ng/mL)",
        attrs={
            "th": {
                "data-toggle": "tooltip",
                "data-placement": "top",
                "title": "Prostate-specific antigen level"
            }
        }
    )

    gleason_score = tables.Column(accessor='sample__clinical__gleason_score', verbose_name='Gleason Score')
    ## Adding tooltip to the column
    gleason_score = tables.Column(
        accessor='sample__clinical__gleason_score',
        verbose_name="Gleason Score",
        attrs={
            "th": {
                "data-toggle": "tooltip",
                "data-placement": "top",
                "title": "Grading system to evaluate the aggressiveness of prostate cancer"
            }
        }
    )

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
    ## Adding tooltip to the column
    damico = tables.Column(
        accessor='sample__clinical__damico_risk_classification',
        verbose_name="D\'Amico Risk Classification",
        attrs={
            "th": {
                "data-toggle": "tooltip",
                "data-placement": "top",
                "title": "Classification used to categorize newly diagnosed, clinically localized prostate cancer into risk groups"
            }
        }
    )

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
    # --- NEW COLUMNS ADDED TO CONTROL HEADERS --- by SK
    gene_symbol = tables.Column(verbose_name='Gene Symbol')
    total_read_depth = tables.Column(verbose_name='Total Read Depth')
    alternate_allele_frequency = tables.Column(verbose_name='Alternate Allele Frequency')
    consequence = tables.Column(verbose_name='Consequence')
    exon = tables.Column(verbose_name='Exon')
    gnomad_af = tables.Column(verbose_name='GnomAD AF')
    cadd_phred = tables.Column(verbose_name='CADD Phred')
    clinvar_clinsig = tables.Column(verbose_name='ClinVar Significance')
# --- UPDATED COLUMNS WITH TOOLTIPS ---
    alternate_allele_frequency = tables.Column(
        verbose_name='Alternate Frequency',
        attrs={
            'th': {
                'title': 'The frequency of the alternate allele within the sample.',
                'data-toggle': 'tooltip',
                'data-placement': 'top'
            }
        }
    )
    consequence = tables.Column(
        verbose_name='Consequence',
        attrs={
            'th': {
                'title': 'Functional impact of the sequence variant.',
                'data-toggle': 'tooltip',
                'data-placement': 'top'
            }
        }
    )

    gnomad_af = tables.Column(
        verbose_name='GnomAD AF',
        attrs={
            'th': {
                'title': 'Allele frequency reported in the Genome Aggregation Database.',
                'data-toggle': 'tooltip',
                'data-placement': 'top'
            }
        }
    )
    cadd_phred = tables.Column(
        verbose_name='CADD PHRED score',
        attrs={
            'th': {
                'title': 'Combined Annotation Dependent Depletion score used for predicting variant pathogenicity.',
                'data-toggle': 'tooltip',
                'data-placement': 'top'
            }
        }
    )

    clinvar_clinsig = tables.Column(
        verbose_name='ClinVar significance',
        attrs={
            'th': {
                'title': 'Clinical significance of the variant as reported in the ClinVar database.',
                'data-toggle': 'tooltip',
                'data-placement': 'top'
            }
        }
    )
    ###Added by SK ======================
    # 1. Format the Consequence column
    def render_consequence(self, value):
        if value:
            # 1. Apply standard formatting (e.g., 'missense_variant' -> 'Missense variant')
            formatted_value = value.replace('_', ' ').capitalize()

            # 2. Override specific acronyms that capitalize() converted to lowercase
            formatted_value = formatted_value.replace('Gsr', 'GSR')


            return formatted_value

        return value

    # 2. Format the ClinVar Significance column
    def render_clinvar_clinsig(self, value):
        if value:
            return value.replace('_', ' ').capitalize()
        return value
    #=============================

   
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
    ### added by SK for tooltip feature ==================
    cnv_call = tables.Column(
        verbose_name="CNV Call",
         attrs={
            'th': {
                'title': "Copy number variation classification (e.g. Gain,Loss)",
                'data-toggle': 'tooltip',
                'data-placement': 'top'
            }
        }
    )

    cnv_log2 = tables.Column(
        verbose_name="CNV Log2",
         attrs={
            'th': {
                'title': "Log2 transformed copy number ratio",
                'data-toggle': 'tooltip',
                'data-placement': 'top'
            }
        }
    )

    cnv_copy = tables.Column(
        verbose_name="CNV Copy",
         attrs={
            'th': {
                'title': "Estimated absolute copy number",
                'data-toggle': 'tooltip',
                'data-placement': 'top'
            }
        }
    )
    
    def render_cnv_call(self, value):
        if value:
            # 1. Apply standard formatting (e.g., 'gain' -> 'Gain')
            formatted_value = value.capitalize()
            formatted_value = formatted_value.replace('Gain-high','Gain-High')
            # 2. Override specific acronyms that capitalize() converted to lowercase
            formatted_value = formatted_value.replace('Gsr', 'GSR')

            # You can chain more here if you have other acronyms in the future!
            # formatted_value = formatted_value.replace('Snv', 'SNV').replace('Cnv', 'CNV')

            return formatted_value

        return value

    def render_cnv_log2(self, value):
        return f"{value:.3f}" if value is not None else "-"
    #def render_cnv_copy(self, value):
        #return f"{value:.3f}" if value is not None else "-"

    def render_cnv_copy(self, value):
        if value is None:
            return "-"

    # scientific notation for very small values
        if abs(value) < 0.001:
            return f"{value:.3e}"
        return f"{value:.3f}"
    #======================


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

    # updated this code by SK to fix the server error 500 caused by sorting the patient header column under 'Update' option/feature
    patient = tables.TemplateColumn('<a href="{% url \'browse_update_data_tab1\' record.pdx_id record.sample  %}">{{record.sample.patient}}</a>',order_by='sample__patient__patient_number',verbose_name='Patient')
   
    sample = tables.TemplateColumn('<a href="{% url \'browse_update_data_tab1\' record.pdx_id record.sample  %}">{{record.sample}}</a>')
    
    pdx_id = tables.TemplateColumn('<a href="{% url \'browse_update_data_tab1\' record.pdx_id record.sample  %}">{{ record.pdx_id }}</a>')

    class Meta:
        attrs = {
            'class': 'table table-bordered table-hover table-striped',
            'id': 'browse-table'
        }  



