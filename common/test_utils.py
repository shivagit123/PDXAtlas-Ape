"""
Common utilities for tests across all apps
"""
from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from clinical.models import Patient, TumorSample, Clinical
from pdx.models import Pdx, PdxBiomarkers


class BaseTestCase(TestCase):
    """Base test case with common setup methods"""
    
    def setUp(self):
        """Set up test data that's commonly needed across apps"""
        self.test_user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword123'
        )
    
    def create_test_patient(self, patient_number='TEST001'):
        """Create a test patient"""
        now = timezone.now()
        return Patient.objects.create(
            patient_number=patient_number,
            psa='5.2',
            sex='Male',
            patient_diagnosis='Prostate Cancer',
            dCreated=now,
            dAudit=now
        )
    
    def create_test_tumor_sample(self, sample_id='TEST001R', patient=None):
        """Create a test tumour sample"""
        if patient is None:
            patient = self.create_test_patient()
        
        now = timezone.now()
        return TumorSample.objects.create(
            id=sample_id,
            patient=patient,
            age_sample_collected=65,
            age_binned_sample_collected='65-69',
            dCreated=now,
            dAudit=now
        )
    
    def create_test_clinical(self, sample=None):
        """Create test clinical data"""
        if sample is None:
            sample = self.create_test_tumor_sample()
        
        now = timezone.now()
        return Clinical.objects.create(
            sample=sample,
            sample_site='Prostate',
            sample_source='Biopsy',
            pathology_tumor_diagnosis='Adenocarcinoma',
            gleason_score=7,
            primary_gleason_index=3,
            secondary_gleason_index=4,
            isup_grade_group='Grade Group 2',
            dCreated=now,
            dAudit=now
        )
    
    def create_test_pdx_biomarkers(self, pdx_id=1):
        """Create test PDX biomarkers"""
        now = timezone.now()
        return PdxBiomarkers.objects.create(
            id=pdx_id,
            markers_ar='Y',
            markers_psa='Y',
            markers_psma='N',
            markers_ne='N',
            markers_erg='Y',
            dCreated=now,
            dAudit=now
        )
    
    def create_test_pdx(self, sample=None, biomarkers=None):
        """Create test PDX data"""
        if sample is None:
            sample = self.create_test_tumor_sample()
        
        if biomarkers is None:
            biomarkers = self.create_test_pdx_biomarkers()
        
        now = timezone.now()
        return Pdx.objects.create(
            id=biomarkers,
            sample=sample,
            pdx_id='TEST001R',
            pdx_current_generation='P3',
            avg_pdx_generation_time='45 ± 5',
            host_strain_source='NOD SCID',
            host_strain_immunesystem_humanised='NO',
            pdx_host_type='Mouse',
            pdx_graft_site='Subcutaneous',
            dCreated=now,
            dAudit=now
        )
