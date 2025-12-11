from django.db import models
from django.urls import reverse
from clinical.models import TumorSample
import datetime


class Pdx(models.Model):
    """
    Each PDX line has a unique auto-assigned ID and is associated with a tumour sample.
    Each tumour sample can have many associated PDXs however the assumed use is that there will be at most two
    associated PDXs (Cx or intact)
    Each PDX line has a unique auto-assigned ID and is associated with a PdxBiomarkers id 
    """
    class BinaryChoice(models.TextChoices):
        YES = 'YES', 'Yes'
        NO = 'NO', 'No'
        

    id = models.OneToOneField('PdxBiomarkers', on_delete= models.CASCADE,primary_key=True,db_column='id')#related_query_name='pdx_index'
    sample = models.ForeignKey(TumorSample, models.CASCADE, verbose_name='Sample ID', related_name='related_pdxs')  # eg 224R
    pdx_id = models.CharField(max_length=11, blank=True,unique=True, null=True, verbose_name='PDX ID')  # eg 224R or 224R Cx
    host_strain_source = models.CharField(max_length=255, verbose_name='Host Strain (and Source)',null=True)
    host_strain_immunesystem_humanised = models.CharField(max_length=10, verbose_name='Host Strain Immune system Humanised',null=True)
    pdx_host_type = models.CharField(max_length=31, blank=True, null=True, verbose_name='PDX Host Type')
    pdx_graft_site = models.CharField(max_length=31, blank=True, null=True, verbose_name='PDX Graft Site')
    pdx_current_generation = models.CharField(max_length=11, verbose_name='Current PDX Generation')
    avg_pdx_generation_time = models.CharField(max_length=11, verbose_name='Average PDX Generation Time (days ± SEM)')
    tumor_preparation = models.CharField(max_length=255, verbose_name='Tumour preparation2', null=True)
    tumor_characterization_technology = models.CharField(max_length=255, verbose_name='Tumour characterization Technology',null=True)
    tumor_confirmed_not_tobe_mouse_EBV_origin = models.CharField(max_length=255, verbose_name='Tumour confirmed not to be of Mouse/EBV origin',null=True)
    passage_qa_performed = models.CharField(max_length=255, verbose_name='Passage QA performed',null=True)
    pdx_model_availability = models.CharField(max_length=255,blank=True,verbose_name='PDX model availability',null=True)
    host_strain_source = models.CharField(max_length=255, verbose_name='Host Strain (and Source)',null=True)
    host_strain_immunesystem_humanised = models.CharField(max_length=10, verbose_name='Host Strain Immune system Humanised',null=True, choices=BinaryChoice.choices)
    pubmed_id = models.CharField(max_length=55,blank=True, null=True, verbose_name='Pubmed ID')
    governance_restriction_for_distribution = models.CharField(max_length=255, verbose_name='Governance restriction for distribution',null=True)
    dCreated = models.DateTimeField(verbose_name='Created Date', null=True, default= datetime.datetime.now())
    dAudit = models.DateTimeField(verbose_name='Audit Date', null=True)

    class Meta:
        db_table = 'pdx_details'
        verbose_name = 'PDX'
        verbose_name_plural = 'PDX Details'

    def __str__(self):
        return f"{self.pdx_id}"
        #return self.pdx_id
    def get_absolute_url(self):
        #TODO update ,  kwargs={'pdx_pk':self.id}
        return reverse("custom_sample_edit", kwargs={'slug':self.slug, 'pk':self.id})

class PdxBiomarkers(models.Model):
    """
    PDXBiomarker has a one-to-one relationship with PDX, they share the same unique ID.
    If the PDX is deleted, the PDXBiomarker details are also deleted.
    """
    #id = models.OneToOneField('Pdx', models.CASCADE,primary_key=True,db_column="id")
    #pdx_details = models.ForeignKey(Pdx, models.CASCADE) #e.g. 1,4,7
    class BinaryChoiceYN(models.TextChoices):
        Y = 'Y', 'Yes'
        N = 'N', 'No'
    id = models.IntegerField(primary_key=True, unique=True, verbose_name='PDX Detail ID')  # eg 1,2,3,4,
    markers_ar = models.CharField(max_length=1, blank=True, null=True, choices=BinaryChoiceYN.choices, verbose_name="Markers AR")
    markers_psa = models.CharField(max_length=1, blank=True, null=True, choices=BinaryChoiceYN.choices, verbose_name="Markers PSA")
    markers_psma = models.CharField(max_length=1, blank=True, null=True, choices=BinaryChoiceYN.choices, verbose_name="Markers PSMA")
    markers_ne = models.CharField(max_length=1, blank=True, null=True, choices=BinaryChoiceYN.choices, verbose_name="Markers NE")
    markers_erg = models.CharField(max_length=1, blank=True, null=True, choices=BinaryChoiceYN.choices, verbose_name="Markers ERG")
    consistent_with_original = models.CharField(max_length=255, blank=True, null=True)
    dCreated = models.DateTimeField(verbose_name='Created Date', null=True, default= datetime.datetime.now())
    dAudit = models.DateTimeField(verbose_name='Audit Date', null=True)

    class Meta:
        db_table = 'pdx_biomarkers'
        verbose_name = 'Biomarkers'
        verbose_name_plural = 'Biomarkers'

    def __str__(self):
        return f"{self.id}"
    



