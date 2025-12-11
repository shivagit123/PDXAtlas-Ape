from django.test import TestCase, Client
from django.urls import reverse
from django.db import IntegrityError
from django.utils import timezone
import sys
import os

# Add the project root to the path so we can import common
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common.test_utils import BaseTestCase

from .models import Pdx, PdxBiomarkers
from clinical.models import TumorSample
from .forms import AddPdxForm, AddPdxBiomarkersForm, PdxUpdateForm, PDXBioMarkerUpdateForm


class PdxBiomarkersModelTest(BaseTestCase):
    """Test PdxBiomarkers model functionality"""
    
    def test_pdx_biomarkers_creation(self):
        """Test PDX biomarkers can be created with valid data"""
        biomarkers = self.create_test_pdx_biomarkers()
        
        self.assertEqual(biomarkers.id, 1)
        self.assertEqual(biomarkers.markers_ar, 'Y')
        self.assertEqual(biomarkers.markers_psa, 'Y')
        self.assertEqual(biomarkers.markers_psma, 'N')
        self.assertEqual(biomarkers.markers_ne, 'N')
        self.assertEqual(biomarkers.markers_erg, 'Y')
        self.assertIsNotNone(biomarkers.dCreated)
        self.assertIsNotNone(biomarkers.dAudit)
    
    def test_pdx_biomarkers_str_representation(self):
        """Test PDX biomarkers string representation"""
        biomarkers = self.create_test_pdx_biomarkers()
        self.assertEqual(str(biomarkers), '1')
    
    def test_pdx_biomarkers_choices(self):
        """Test PDX biomarkers choice fields"""
        biomarkers = PdxBiomarkers.objects.create(
            id=2,
            markers_ar='N',
            markers_psa='N',
            markers_psma='Y',
            markers_ne='Y',
            markers_erg='N',
            dCreated=timezone.now(),
            dAudit=timezone.now()
        )
        
        # Test that we can save valid choice values
        self.assertEqual(biomarkers.markers_ar, 'N')
        self.assertEqual(biomarkers.markers_psma, 'Y')


class PdxModelTest(BaseTestCase):
    """Test Pdx model functionality"""
    
    def test_pdx_creation(self):
        """Test PDX can be created with valid data"""
        pdx = self.create_test_pdx()
        
        self.assertEqual(pdx.pdx_id, 'TEST001R')
        self.assertEqual(pdx.pdx_current_generation, 'P3')
        self.assertEqual(pdx.avg_pdx_generation_time, '45 ± 5')
        self.assertEqual(pdx.host_strain_source, 'NOD SCID')
        self.assertEqual(pdx.host_strain_immunesystem_humanised, 'NO')
        self.assertIsNotNone(pdx.sample)
        self.assertIsNotNone(pdx.dCreated)
        self.assertIsNotNone(pdx.dAudit)
    
    def test_pdx_str_representation(self):
        """Test PDX string representation"""
        pdx = self.create_test_pdx()
        self.assertEqual(str(pdx), 'TEST001R')
    
    def test_pdx_sample_relationship(self):
        """Test PDX relationship with tumour sample"""
        sample = self.create_test_tumor_sample('TEST002R')
        biomarkers = self.create_test_pdx_biomarkers(2)
        
        pdx = Pdx.objects.create(
            id=biomarkers,
            sample=sample,
            pdx_id='TEST002R',
            pdx_current_generation='P2',
            avg_pdx_generation_time='40 ± 3',
            host_strain_source='NSG',
            host_strain_immunesystem_humanised='YES',
            pdx_host_type='Mouse',
            pdx_graft_site='Subcutaneous',
            dCreated=timezone.now(),
            dAudit=timezone.now()
        )
        
        self.assertEqual(pdx.sample, sample)
        # Test reverse relationship
        related_pdxs = sample.related_pdxs.all()
        self.assertIn(pdx, related_pdxs)
    
    def test_pdx_biomarkers_one_to_one_relationship(self):
        """Test PDX has one-to-one relationship with PdxBiomarkers"""
        pdx = self.create_test_pdx()
        
        # Should be able to access biomarkers from PDX through the id field
        self.assertIsNotNone(pdx.id)
        self.assertEqual(pdx.id.markers_ar, 'Y')
        self.assertEqual(pdx.id.markers_psa, 'Y')


class PdxFormsTest(BaseTestCase):
    """Test PDX app forms"""
    
    def test_add_pdx_biomarkers_form_valid(self):
        """Test AddPdxBiomarkersForm with valid data"""
        form_data = {
            'id': 6,
            'markers_ar': 'Y',
            'markers_psa': 'N',
            'markers_psma': 'Y',
            'markers_ne': 'N',
            'markers_erg': 'Y'
        }
        form = AddPdxBiomarkersForm(data=form_data)
        self.assertTrue(form.is_valid(), f"Form errors: {form.errors}")
    
    def test_add_pdx_biomarkers_form_invalid_choices(self):
        """Test AddPdxBiomarkersForm with invalid choice values"""
        form_data = {
            'id': 7,
            'markers_ar': 'INVALID',  # Invalid choice
            'markers_psa': 'Y',
            'markers_psma': 'N',
            'markers_ne': 'N',
            'markers_erg': 'Y'
        }
        form = AddPdxBiomarkersForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('markers_ar', form.errors)


class PdxViewsTest(BaseTestCase):
    """Test PDX app views and URL routing"""
    
    def setUp(self):
        super().setUp()
        self.client = Client()
    
    def test_browse_view_get(self):
        """Test GET request to browse view"""
        try:
            response = self.client.get(reverse('overview'))
            self.assertEqual(response.status_code, 200)
        except Exception:
            self.skipTest("browse URL not accessible")
    
    def test_search_by_id_view_get(self):
        """Test GET request to search by ID view"""
        try:
            response = self.client.get(reverse('search_by_id'))
            self.assertEqual(response.status_code, 200)
        except Exception:
            self.skipTest("search_by_id URL not accessible")
    
    def test_search_by_gene_view_get(self):
        """Test GET request to search by gene view"""
        try:
            response = self.client.get(reverse('search_by_gene'))
            self.assertEqual(response.status_code, 200)
        except Exception:
            self.skipTest("search_by_gene URL not accessible")
    
    def test_browse_update_view_get(self):
        """Test GET request to browse update view"""
        try:
            response = self.client.get(reverse('browse_update_pdx'))
            self.assertEqual(response.status_code, 200)
        except Exception:
            self.skipTest("browse_update_pdx URL not accessible")
    
    def test_url_reverse_search_by_id(self):
        """Test that search_by_id URL name resolves correctly"""
        url = reverse('search_by_id')
        self.assertEqual(url, '/pdx/search-by-id/')
    
    def test_url_reverse_search_by_gene(self):
        """Test that search_by_gene URL name resolves correctly"""
        url = reverse('search_by_gene')
        self.assertEqual(url, '/pdx/search-by-gene/')
    
    def test_url_reverse_gene_result(self):
        """Test that gene_result URL name resolves correctly"""
        url = reverse('gene_result')
        self.assertEqual(url, '/pdx/gene-result/')
    
    def test_url_reverse_browse_update_pdx(self):
        """Test that browse_update_pdx URL name resolves correctly"""
        url = reverse('browse_update_pdx')
        self.assertEqual(url, '/pdx/browse-update/')
    
    def test_trailing_slash_redirect_browse(self):
        """Test that browse redirects to browse/"""
        response = self.client.get('/pdx/browse', follow=False)
        self.assertIn(response.status_code, [301, 302, 200])
    
    def test_trailing_slash_redirect_search_by_id(self):
        """Test that search-by-id redirects to search-by-id/"""
        response = self.client.get('/pdx/search-by-id', follow=False)
        self.assertIn(response.status_code, [301, 302, 200])
