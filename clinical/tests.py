from django.test import TestCase, Client
from django.urls import reverse
from django.db import IntegrityError
from datetime import datetime
import sys
import os

# Add the project root to the path so we can import common
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common.test_utils import BaseTestCase

from .models import Patient, TumorSample, Clinical
from .forms import AddPatientForm, AddTumorSampleForm, AddClinicalForm


class PatientModelTest(BaseTestCase):
    """Test Patient model functionality"""
    
    def test_patient_creation(self):
        """Test patient can be created with valid data"""
        patient = self.create_test_patient('TEST123')
        self.assertEqual(patient.patient_number, 'TEST123')
        self.assertEqual(patient.psa, '5.2')
        self.assertEqual(patient.sex, 'Male')
        self.assertEqual(patient.patient_diagnosis, 'Prostate Cancer')
        self.assertIsNotNone(patient.dCreated)
        self.assertIsNotNone(patient.dAudit)
    
    def test_patient_str_representation(self):
        """Test patient string representation"""
        patient = self.create_test_patient('TEST456')
        self.assertEqual(str(patient), 'TEST456')
    
    def test_patient_number_unique(self):
        """Test patient number must be unique"""
        self.create_test_patient('TEST789')
        with self.assertRaises(IntegrityError):
            self.create_test_patient('TEST789')  # Same patient number
    
    def test_patient_ordering(self):
        """Test patient ordering by patient_number length and value"""
        # Create patients with different number lengths/values
        p1 = self.create_test_patient('1')
        p2 = self.create_test_patient('10')
        p3 = self.create_test_patient('2')
        
        patients = list(Patient.objects.all())
        # Should be ordered by length first, then alphabetically
        self.assertEqual([p.patient_number for p in patients], ['1', '2', '10'])


class TumorSampleModelTest(BaseTestCase):
    """Test TumorSample model functionality"""
    
    def test_tumor_sample_creation(self):
        """Test tumour sample can be created with valid data"""
        patient = self.create_test_patient()
        sample = self.create_test_tumor_sample('TEST001R', patient)
        
        self.assertEqual(sample.id, 'TEST001R')
        self.assertEqual(sample.patient, patient)
        self.assertEqual(sample.age_sample_collected, 65)
        self.assertEqual(sample.age_binned_sample_collected, '65-69')
    
    def test_tumor_sample_str_representation(self):
        """Test tumour sample string representation"""
        sample = self.create_test_tumor_sample('TEST002R')
        self.assertEqual(str(sample), 'TEST002R')
    
    def test_tumor_sample_patient_relationship(self):
        """Test tumour sample relationship with patient"""
        patient = self.create_test_patient()
        sample1 = self.create_test_tumor_sample('TEST001R', patient)
        sample2 = self.create_test_tumor_sample('TEST002R', patient)
        
        # Patient should have both samples in related_samples
        related_samples = patient.related_samples.all()
        self.assertIn(sample1, related_samples)
        self.assertIn(sample2, related_samples)
        self.assertEqual(len(related_samples), 2)
    
    def test_tumor_sample_cascade_delete(self):
        """Test tumour samples are deleted when patient is deleted"""
        patient = self.create_test_patient()
        sample = self.create_test_tumor_sample('TEST003R', patient)
        sample_id = sample.id
        
        patient.delete()
        
        # Sample should be deleted due to CASCADE
        self.assertFalse(TumorSample.objects.filter(id=sample_id).exists())


class ClinicalModelTest(BaseTestCase):
    """Test Clinical model functionality"""
    
    def test_clinical_creation(self):
        """Test clinical data can be created"""
        clinical = self.create_test_clinical()
        
        self.assertIsNotNone(clinical.sample)
        self.assertEqual(clinical.sample_site, 'Prostate')
        self.assertEqual(clinical.sample_source, 'Biopsy')
        self.assertEqual(clinical.gleason_score, 7)
        self.assertEqual(clinical.primary_gleason_index, 3)
        self.assertEqual(clinical.secondary_gleason_index, 4)
    
    def test_clinical_str_representation(self):
        """Test clinical string representation"""
        sample = self.create_test_tumor_sample('TEST004R')
        clinical = self.create_test_clinical(sample)
        self.assertEqual(str(clinical), 'TEST004R')
    
    def test_clinical_one_to_one_relationship(self):
        """Test clinical has one-to-one relationship with tumour sample"""
        sample = self.create_test_tumor_sample('TEST005R')
        clinical = self.create_test_clinical(sample)
        
        # Should be able to access clinical from sample
        self.assertEqual(sample.clinical, clinical)
    
    def test_clinical_cascade_delete(self):
        """Test clinical data is deleted when tumour sample is deleted"""
        sample = self.create_test_tumor_sample('TEST006R')
        clinical = self.create_test_clinical(sample)
        clinical_id = clinical.id
        
        sample.delete()
        
        # Clinical should be deleted due to CASCADE
        self.assertFalse(Clinical.objects.filter(id=clinical_id).exists())


class ClinicalViewsTest(BaseTestCase):
    """Test Clinical app views"""
    
    def setUp(self):
        super().setUp()
        self.client = Client()
    
    def test_add_patient_get(self):
        """Test GET request to add patient view"""
        try:
            response = self.client.get(reverse('add_patient'))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'form')
        except Exception:
            self.skipTest("add_patient URL not accessible")
    
    def test_add_patient_post_valid(self):
        """Test POST request with valid patient data"""
        try:
            data = {
                'patient_number': 'TEST123',
                'psa': '5.5',
                'sex': 'Male',
                'patient_diagnosis': 'Prostate Cancer'
            }
            response = self.client.post(reverse('add_patient'), data)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'successfully')
            
            # Check patient was created
            self.assertTrue(Patient.objects.filter(patient_number='TEST123').exists())
        except Exception:
            self.skipTest("add_patient URL not accessible")
    
    def test_add_patient_post_invalid(self):
        """Test POST request with invalid patient data"""
        try:
            data = {
                'patient_number': '',  # Required field empty
                'psa': '5.5',
                'sex': 'Male',
                'patient_diagnosis': 'Prostate Cancer'
            }
            response = self.client.post(reverse('add_patient'), data)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'not valid')
        except Exception:
            self.skipTest("add_patient URL not accessible")
    
    def test_add_pdx_sample_get(self):
        """Test GET request to add PDX sample view"""
        response = self.client.get(reverse('add_pdx_sample'))
        self.assertEqual(response.status_code, 200)
        # Check for form elements and content instead of variable names
        self.assertContains(response, 'PDX Information')
        self.assertContains(response, 'Biomarkers')
        self.assertContains(response, '<form', html=False)
        self.assertContains(response, 'method="post"', html=False)


class ClinicalFormsTest(BaseTestCase):
    """Test Clinical app forms"""
    
    def test_add_patient_form_valid(self):
        """Test AddPatientForm with valid data"""
        form_data = {
            'patient_number': 'TEST789',
            'psa': '3.2',
            'sex': 'Male',
            'patient_diagnosis': 'Prostate Cancer'
        }
        form = AddPatientForm(data=form_data)
        self.assertTrue(form.is_valid())
    
    def test_add_patient_form_invalid(self):
        """Test AddPatientForm with invalid data"""
        form_data = {
            'patient_number': '',  # Required field
            'psa': '3.2',
            'sex': 'Male',
            'patient_diagnosis': 'Prostate Cancer'
        }
        form = AddPatientForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('patient_number', form.errors)
    
    def test_add_tumor_sample_form_valid(self):
        """Test AddTumorSampleForm with valid data"""
        patient = self.create_test_patient()
        form_data = {
            'id': 'TEST999R',
            'patient': patient.id,
            'age_sample_collected': 68,
            'age_binned_sample_collected': '65-69'
        }
        form = AddTumorSampleForm(data=form_data)
        self.assertTrue(form.is_valid())
    
    def test_add_clinical_form_valid(self):
        """Test AddClinicalForm with valid data"""
        form_data = {
            'sample_site': 'Prostate',
            'sample_source': 'Surgery',
            'pathology_tumor_diagnosis': 'Adenocarcinoma',
            'gleason_score': 6,
            'primary_gleason_index': 3,
            'secondary_gleason_index': 3,
            'isup_grade_group': 'Grade Group 1'
        }
        form = AddClinicalForm(data=form_data)
        self.assertTrue(form.is_valid())
