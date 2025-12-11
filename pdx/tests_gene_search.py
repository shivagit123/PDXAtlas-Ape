"""
Tests for gene search functionality including fallback to gene_details table.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.http import JsonResponse
from django.db.models import Q
import sys
import os

# Add the project root to the path so we can import common
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common.test_utils import BaseTestCase

from mutations.models import Gene_Details, Gene_Details_All, Mutation, CnvCurated, Experiments, Experiments_platform
from pdx.models import PdxBiomarkers, Pdx
from pdx.views import get_gene_info, get_go_process
from django.utils import timezone


class GeneDetailsAllModelTest(BaseTestCase):
    """Test Gene_Details_All model functionality"""
    
    def test_gene_details_all_creation(self):
        """Test gene details all can be created with valid data"""
        gene = Gene_Details_All.objects.create(
            gene_name='cytochrome P450 family 19 subfamily A member 1',
            gene_symbol='CYP19A1',
            gene_desc='aromatase',
            synonyms='CYP19;CYAR;P-450AROM',
            chromosome='15',
            locus='15q21.2',
            gene_type='protein-coding',
            entrez_id=1588,
            hgnc_id=2594,
            go_process=b'steroid_hormone_biosynthesis|aromatase_activity'
        )
        
        self.assertEqual(gene.gene_name, 'cytochrome P450 family 19 subfamily A member 1')
        self.assertEqual(gene.gene_symbol, 'CYP19A1')
        self.assertEqual(gene.gene_desc, 'aromatase')
        self.assertEqual(gene.chromosome, '15')
        self.assertEqual(gene.entrez_id, 1588)
        self.assertEqual(gene.hgnc_id, 2594)
    
    def test_gene_details_all_without_go_process(self):
        """Test gene details all can be created without go_process"""
        gene = Gene_Details_All.objects.create(
            gene_symbol='SRY',
            gene_name='sex determining region Y',
            gene_desc='testis determining factor'
        )
        
        self.assertEqual(gene.gene_symbol, 'SRY')
        self.assertIsNone(gene.go_process)
    
    def test_gene_details_all_str_representation(self):
        """Test gene details all string representation with gene_symbol"""
        gene = Gene_Details_All.objects.create(
            gene_symbol='TEST1',
            gene_name='Test Gene 1'
        )
        self.assertEqual(str(gene), 'TEST1')
    
    def test_gene_details_all_str_representation_no_symbol(self):
        """Test gene details all string representation without gene_symbol"""
        # When gene_symbol is None, __str__ should return gene_id
        gene = Gene_Details_All.objects.create(
            gene_name='Test Gene No Symbol'
        )
        self.assertEqual(str(gene), str(gene.gene_id))


class GetGeneInfoHelperTest(BaseTestCase):
    """Test get_gene_info helper function"""
    
    def setUp(self):
        super().setUp()
        self.biomarkers = self.create_test_pdx_biomarkers()
        self.experiment = Experiments.objects.create(
            id=1,
            name='Test Experiment',
            data_source='Test'
        )
        self.platform = Experiments_platform.objects.create(
            id=1,
            platform='Test Platform',
            experiment_id=1
        )
    
    def test_get_gene_info_from_merged_table(self):
        """Test get_gene_info returns data from gene_details_merged when available"""
        # Create gene in merged table
        gene_merged = Gene_Details.objects.create(
            gene_symbol='TP53',
            gene_name='tumour protein p53',
            go_process=b'test_go_process'
        )
        
        result = get_gene_info('TP53')
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['gene_symbol'], 'TP53')
        self.assertEqual(result[0]['gene_name'], 'tumour protein p53')
    
    def test_get_gene_info_fallback_to_all_table(self):
        """Test get_gene_info falls back to gene_details when not in merged"""
        # Create gene only in all table
        gene_all = Gene_Details_All.objects.create(
            gene_symbol='CYP19A1',
            gene_name='cytochrome P450 family 19 subfamily A member 1',
            gene_desc='aromatase'
        )
        
        result = get_gene_info('CYP19A1')
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['gene_symbol'], 'CYP19A1')
        self.assertEqual(result[0]['gene_name'], 'cytochrome P450 family 19 subfamily A member 1')
    
    def test_get_gene_info_prefers_merged_over_all(self):
        """Test get_gene_info prefers merged table even if gene exists in both"""
        # Create same gene in both tables
        gene_merged = Gene_Details.objects.create(
            gene_symbol='BRCA1',
            gene_name='BRCA1 merged',
            gene_desc='Description from merged',
            go_process=b'test_go_process'  # Required field
        )
        
        gene_all = Gene_Details_All.objects.create(
            gene_symbol='BRCA1',
            gene_name='BRCA1 all',
            gene_desc='Description from all'
        )
        
        result = get_gene_info('BRCA1')
        
        # Should return from merged table
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['gene_name'], 'BRCA1 merged')
        self.assertEqual(result[0]['gene_desc'], 'Description from merged')
    
    def test_get_gene_info_returns_empty_when_not_found(self):
        """Test get_gene_info returns empty list when gene not found in either table"""
        result = get_gene_info('NONEXISTENT')
        
        self.assertEqual(len(result), 0)
        self.assertIsInstance(result, list)


class GetGoProcessHelperTest(BaseTestCase):
    """Test get_go_process helper function"""
    
    def test_get_go_process_with_valid_data(self):
        """Test get_go_process processes valid go_process data"""
        gene = Gene_Details.objects.create(
            gene_symbol='TEST1',
            go_process=b'process1|process2|process3'
        )
        gene_info = list(Gene_Details.objects.filter(gene_symbol='TEST1').values())
        
        result = get_go_process(gene_info)
        
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0], 'Process1')
        self.assertEqual(result[1], 'Process2')
        self.assertEqual(result[2], 'Process3')
    
    def test_get_go_process_with_none(self):
        """Test get_go_process handles None go_process"""
        gene = Gene_Details_All.objects.create(
            gene_symbol='TEST2'
        )
        gene_info = list(Gene_Details_All.objects.filter(gene_symbol='TEST2').values())
        
        result = get_go_process(gene_info)
        
        self.assertEqual(result, [])
    
    def test_get_go_process_with_empty_list(self):
        """Test get_go_process handles empty gene_info"""
        result = get_go_process([])
        
        self.assertEqual(result, [])
    
    def test_get_go_process_with_none_gene_info(self):
        """Test get_go_process handles None gene_info"""
        result = get_go_process(None)
        
        self.assertEqual(result, [])


class SearchByGeneViewTest(BaseTestCase):
    """Test searchByGene view function"""
    
    def setUp(self):
        super().setUp()
        self.client = Client()
    
    def test_search_by_gene_autocomplete_merged_table(self):
        """Test autocomplete searches gene_details_merged"""
        Gene_Details.objects.create(
            gene_symbol='TP53',
            gene_name='tumour protein p53',
            go_process=b'test_go_process'  # Required field
        )
        
        response = self.client.get(reverse('search_by_gene'), {'term': 'TP53'})
        
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response, JsonResponse)
        data = response.json()
        self.assertIn('TP53', data)
    
    def test_search_by_gene_autocomplete_all_table(self):
        """Test autocomplete searches gene_details when not in merged"""
        Gene_Details_All.objects.create(
            gene_symbol='CYP19A1',
            gene_name='cytochrome P450 family 19 subfamily A member 1'
        )
        
        response = self.client.get(reverse('search_by_gene'), {'term': 'CYP19A1'})
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('CYP19A1', data)
    
    def test_search_by_gene_autocomplete_both_tables(self):
        """Test autocomplete searches both tables and removes duplicates"""
        Gene_Details.objects.create(
            gene_symbol='BRCA1',
            gene_name='BRCA1',
            go_process=b'test_go_process'  # Required field
        )
        Gene_Details_All.objects.create(
            gene_symbol='CYP19A1',
            gene_name='CYP19A1'
        )
        
        response = self.client.get(reverse('search_by_gene'), {'term': 'BR'})
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        # Should find BRCA1 from merged table
        self.assertIn('BRCA1', data)
    
    def test_search_by_gene_autocomplete_by_symbol(self):
        """Test autocomplete searches by gene_symbol"""
        Gene_Details_All.objects.create(
            gene_symbol='SRY',
            gene_name='sex determining region Y'
        )
        
        response = self.client.get(reverse('search_by_gene'), {'term': 'SRY'})
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('SRY', data)
    
    def test_search_by_gene_autocomplete_by_name(self):
        """Test autocomplete searches by gene_name"""
        Gene_Details_All.objects.create(
            gene_symbol='CYP19A1',
            gene_name='cytochrome P450 family 19 subfamily A member 1'
        )
        
        response = self.client.get(reverse('search_by_gene'), {'term': 'cytochrome'})
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('CYP19A1', data)
    
    def test_search_by_gene_page_load(self):
        """Test searchByGene page loads without term parameter"""
        response = self.client.get(reverse('search_by_gene'))
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('consequence', response.context)
        self.assertIn('cnv_call', response.context)
        self.assertIn('geneNames', response.context)


class GeneResultViewTest(BaseTestCase):
    """Test geneResult view function with fallback logic"""
    
    def setUp(self):
        super().setUp()
        self.client = Client()
        self.biomarkers = self.create_test_pdx_biomarkers()
        # Create associated Pdx object for the biomarkers
        sample = self.create_test_tumor_sample('GRVT001R')
        self.pdx = Pdx.objects.create(
            id=self.biomarkers,
            sample=sample,
            pdx_id='GRVT001R',
            pdx_current_generation='P1',
            avg_pdx_generation_time='30 ± 5',
            host_strain_source='NOD SCID',
            pdx_host_type='Mouse',
            pdx_graft_site='Subcutaneous',
            dCreated=timezone.now(),
            dAudit=timezone.now()
        )
        self.experiment = Experiments.objects.create(
            id=1,
            name='Test Experiment',
            data_source='Test'
        )
        self.platform = Experiments_platform.objects.create(
            id=1,
            platform='Test Platform',
            experiment_id=1
        )
    
    def test_gene_result_from_merged_table(self):
        """Test geneResult works with gene from merged table"""
        gene = Gene_Details.objects.create(
            gene_symbol='TP53',
            gene_name='tumour protein p53',
            gene_desc='tumour suppressor',
            go_process=b'cell_cycle|apoptosis'
        )
        
        response = self.client.get(reverse('gene_result'), {
            'gene': 'TP53',
            'cnv_call': 'Search By CNV Call Type'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('gene_info', response.context)
        self.assertEqual(len(response.context['gene_info']), 1)
        self.assertEqual(response.context['gene_info'][0]['gene_symbol'], 'TP53')
    
    def test_gene_result_fallback_to_all_table(self):
        """Test geneResult falls back to gene_details when not in merged"""
        gene = Gene_Details_All.objects.create(
            gene_symbol='CYP19A1',
            gene_name='cytochrome P450 family 19 subfamily A member 1',
            gene_desc='aromatase'
        )
        
        response = self.client.get(reverse('gene_result'), {
            'gene': 'CYP19A1',
            'cnv_call': 'Search By CNV Call Type'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('gene_info', response.context)
        self.assertEqual(len(response.context['gene_info']), 1)
        self.assertEqual(response.context['gene_info'][0]['gene_symbol'], 'CYP19A1')
    
    def test_gene_result_with_mutation_data(self):
        """Test geneResult works even when gene only in all table but has mutations"""
        gene = Gene_Details_All.objects.create(
            gene_symbol='SRY',
            gene_name='sex determining region Y'
        )
        
        mutation = Mutation.objects.create(
            id=1,
            experiments_pdx_details=self.biomarkers,
            experiments=self.experiment,
            experiments_platform=self.platform,
            gene_symbol='SRY',
            consequence='missense_variant'
        )
        
        response = self.client.get(reverse('gene_result'), {
            'gene': 'SRY',
            'cnv_call': 'Search By CNV Call Type'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('mutations_info', response.context)
        self.assertIn('mutations_table', response.context)
    
    def test_gene_result_error_when_not_found(self):
        """Test geneResult returns error when gene not found in either table"""
        response = self.client.get(reverse('gene_result'), {
            'gene': 'NONEXISTENT',
            'cnv_call': 'Search By CNV Call Type'
        })
        
        self.assertEqual(response.status_code, 200)
        # Should render error page
        self.assertTemplateUsed(response, 'pdx/error.html')
    
    def test_gene_result_with_cnv_call_filter(self):
        """Test geneResult with CNV call filter"""
        gene = Gene_Details_All.objects.create(
            gene_symbol='TEST1',
            gene_name='Test Gene 1'
        )
        
        # Create CNV with all required fields for processing
        cnv = CnvCurated.objects.create(
            experiments_pdx_details=self.biomarkers,
            experiments=self.experiment,
            experiments_platform=self.platform,
            gene_symbol='TEST1',
            chromosome='1',
            cnv_start=1000,
            cnv_end=2000,
            cnv_log2=0.5,
            cnv_copy=2.5,
            cnv_call='loss'
        )
        
        response = self.client.get(reverse('gene_result'), {
            'gene': 'TEST1',
            'cnv_call': 'loss'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('cnv_table', response.context)
    
    def test_gene_result_with_mutation_filter(self):
        """Test geneResult with mutation consequence filter"""
        gene = Gene_Details_All.objects.create(
            gene_symbol='TEST2',
            gene_name='Test Gene 2'
        )
        
        mutation = Mutation.objects.create(
            id=2,
            experiments_pdx_details=self.biomarkers,
            experiments=self.experiment,
            experiments_platform=self.platform,
            gene_symbol='TEST2',
            consequence='missense_variant'
        )
        
        response = self.client.get(reverse('gene_result'), {
            'gene': 'TEST2',
            'mutations': 'missense_variant'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('mutations_table', response.context)
    
    def test_gene_result_go_process_handling(self):
        """Test geneResult handles go_process correctly"""
        # Test with go_process
        gene_with_go = Gene_Details.objects.create(
            gene_symbol='TEST3',
            go_process=b'process1|process2'
        )
        
        response = self.client.get(reverse('gene_result'), {
            'gene': 'TEST3',
            'cnv_call': 'Search By CNV Call Type'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('go_process', response.context)
        go_process_list = response.context['go_process']
        self.assertEqual(len(go_process_list), 2)
        
        # Test without go_process
        gene_without_go = Gene_Details_All.objects.create(
            gene_symbol='TEST4'
        )
        
        response2 = self.client.get(reverse('gene_result'), {
            'gene': 'TEST4',
            'cnv_call': 'Search By CNV Call Type'
        })
        
        self.assertEqual(response2.status_code, 200)
        self.assertIn('go_process', response2.context)
        go_process_list2 = response2.context['go_process']
        self.assertEqual(go_process_list2, [])

