from django.db import models
from django.db.models.functions import Length


class Patient(models.Model):
    """
    Autoincrement ID exists in SQL table.
    patient_number is type char as it may include dual numbers like '156/231'
    psa can be null
    Sex by default is Male
    Diagnosis by default is Prostate Cancer
    patient_consent by default is 'Yes,subject to ethical review'		
    """
    id = models.AutoField(primary_key=True) 
    patient_number = models.CharField(max_length=31, unique=True, verbose_name='Patient Number') #eg 156,162
    psa = models.CharField(max_length=5,verbose_name='PSA') #16.8, 5.8
    #patient_consent_to_share_data = models.CharField(max_length=50,verbose_name='Consent to share data')  
    patient_consent_to_share_data = models.CharField(max_length=255,null=True,blank=True,default="Yes, subject to ethical review")
    sex = models.CharField(max_length=10,verbose_name='Sex') #Male
    patient_diagnosis = models.CharField(max_length=50,verbose_name='Diagnosis',blank=False) #Prostate Cancer
    dCreated = models.DateTimeField(verbose_name='Created Date', null=True) # 2022-05-01 1:00:00
    dAudit = models.DateTimeField(verbose_name='Audit Date', null=True)

    class Meta:
        db_table = 'patient_details'
        verbose_name = 'Patient'
        verbose_name_plural = 'Patients'
        ordering = [Length('patient_number'), 'patient_number']

    def __str__(self):
        return f"{self.patient_number}"


class TumorSample(models.Model):
    class BinaryChoice(models.TextChoices):
        age20 = '20-24','20-24'
        age25 = '25-29','25-29'
        age30 = '30-35', "30-35"
        age35 = '35-39', "35-39"
        age40 = '40-44', '40-44'
        age45 = '45-49', "45-49"
        age50 = '50-54', "50-54"
        age55 = '55-59','55-59'
        age60 = '60-64','60-64'
        age65 = '65-69', "65-69"
        age70 = '70-74', "70-74"
        age75 = '75-80','75-80'
    # 
    """
    One tumour sample has a unique descriptive ID, entered manually by the user.
    One patient can have many associated tumour samples.
    If the patient is deleted, the tumour sample is also deleted.
    patient is related to Patient ID 
    age_sample_collected is char as the age can be null 
    """
    id = models.CharField(primary_key=True, max_length=11, verbose_name='Sample ID')  # Manually assigned eg 224R
    patient = models.ForeignKey(Patient, on_delete= models.CASCADE, db_column='patient', related_name='related_samples', verbose_name='Patient') #eg 1, 2,12
    age_sample_collected = models.PositiveIntegerField(blank=True, null=True,verbose_name='Age Sample Collected')
    age_binned_sample_collected = models.CharField(blank=True, null=True,verbose_name='Age Sample Collected (binned in 5 year age groups',max_length=10,choices=BinaryChoice.choices)
	
    
    dCreated = models.DateTimeField(verbose_name='Created Date', null=True) # 2022-05-01 1:00:00
    dAudit = models.DateTimeField(verbose_name='Audit Date', null=True)
    
    class Meta:
        db_table = 'tumor_sample'
        verbose_name = 'Tumour Sample'
        verbose_name_plural = 'Tumour Samples'

    def __str__(self):
        return f"{self.id}"   


class Clinical(models.Model):
    """
    Clinical details have a unique auto-assigned ID and are associated with tumour samples.
    One tumour sample has one set of clinical details associated with it.
    If the tumour sample is deleted, the clinical details are deleted.
    """
    #id = models.AutoField(primary_key=True) 
    sample = models.OneToOneField('TumorSample', on_delete=models.CASCADE) #eg 156R 162R
    sample_site = models.CharField(max_length=255, blank=True, null=True)
    sample_source = models.CharField(max_length=255, blank=True, null=True)
    pathology_tumor_diagnosis = models.CharField(max_length=255, blank=True, null=True)
    gleason_score = models.IntegerField(blank=True, null=True)
    primary_gleason_index = models.IntegerField(blank=True, null=True)
    secondary_gleason_index = models.IntegerField(blank=True, null=True)
    tertiary_gleason_index = models.IntegerField(blank=True, null=True)
    isup_grade_group = models.CharField(max_length=31, blank=True, null=True)
    tumour_grade = models.CharField(max_length=31, blank=True, null=True)
    damico_risk_classification = models.CharField(max_length=31, blank=True, null=True)
    tumour_volume_cc = models.FloatField(blank=True, null=True)
    treatment_prior_to_specimen_collection = models.CharField(max_length=255, blank=True, null=True)

    dCreated = models.DateTimeField(verbose_name='Created Date', null=True) # 2022-05-01 1:00:00
    dAudit = models.DateTimeField(verbose_name='Audit Date', null=True)

    class Meta:
        db_table = 'clinical_details'
        verbose_name = 'Clinical'
        verbose_name_plural = 'Clinical Details'

    def __str__(self):
       return f"{self.sample}"

