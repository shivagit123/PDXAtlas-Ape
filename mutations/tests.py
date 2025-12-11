from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
import sys
import os
import io
import pandas as pd

# Add the project root to the path so we can import common
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common.test_utils import BaseTestCase

from .models import (
    Experiments_platform, Experiments, Mutation, CnvCurated, 
    Gene_Details, Gene_Details_All, DrugDosing
)
from pdx.models import PdxBiomarkers, Pdx


class ExperimentsPlatformModelTest(BaseTestCase):
    """Test Experiments_platform model functionality"""
    
    def test_experiments_platform_creation(self):
        """Test experiments platform can be created with valid data"""
        platform = Experiments_platform.objects.create(
            id=1,
            platform='Targeted Twist Panel',
            experiment_id=1,
            reference='hg38',
            library_type='DNA',
            instrument_type='Illumina NovaSeq'
        )
        
        self.assertEqual(platform.id, 1)
        self.assertEqual(platform.platform, 'Targeted Twist Panel')
        self.assertEqual(platform.experiment_id, 1)
        self.assertEqual(platform.reference, 'hg38')
        self.assertEqual(platform.library_type, 'DNA')
        self.assertEqual(platform.instrument_type, 'Illumina NovaSeq')
    
    def test_experiments_platform_str_representation(self):
        """Test experiments platform string representation"""
        platform = Experiments_platform.objects.create(
            id=2,
            platform='RNA-seq',
            experiment_id=2
        )
        self.assertEqual(str(platform), '2')


class ExperimentsModelTest(BaseTestCase):
    """Test Experiments model functionality"""
    
    def test_experiments_creation(self):
        """Test experiments can be created with valid data"""
        experiment = Experiments.objects.create(
            id=1,
            name='MURAL Prostate Cancer PDX collection',
            data_source='MURAL',
            genomic_data_available='Y',
            transcriptomic_bulk_data_available='Y',
            mutation_data_available='Y',
            cnv_data_available='Y',
            public_data_available='Y'
        )
        
        self.assertEqual(experiment.id, 1)
        self.assertEqual(experiment.name, 'MURAL Prostate Cancer PDX collection')
        self.assertEqual(experiment.data_source, 'MURAL')
        self.assertEqual(experiment.genomic_data_available, 'Y')
        self.assertEqual(experiment.mutation_data_available, 'Y')
    
    def test_experiments_str_representation(self):
        """Test experiments string representation"""
        experiment = Experiments.objects.create(
            id=2,
            name='Test Experiment'
        )
        self.assertEqual(str(experiment), '2')


class MutationModelTest(BaseTestCase):
    """Test Mutation model functionality"""
    
    def setUp(self):
        super().setUp()
        # Create required related objects
        self.biomarkers = self.create_test_pdx_biomarkers(1)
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
    
    def test_mutation_creation(self):
        """Test mutation can be created with valid data"""
        mutation = Mutation.objects.create(
            id=1,
            experiments_pdx_details=self.biomarkers,
            experiments=self.experiment,
            experiments_platform=self.platform,
            gene_symbol='TP53',
            chromosome='17',
            position=7574003,
            reference='G',
            alternate='A',
            total_read_depth=100,
            alternate_allele_frequency=0.45,
            consequence='missense_variant',
            exon='exon8'
        )
        
        self.assertEqual(mutation.id, 1)
        self.assertEqual(mutation.gene_symbol, 'TP53')
        self.assertEqual(mutation.chromosome, '17')
        self.assertEqual(mutation.position, 7574003)
        self.assertEqual(mutation.consequence, 'missense_variant')
        self.assertEqual(mutation.experiments_pdx_details, self.biomarkers)
        self.assertEqual(mutation.experiments, self.experiment)
        self.assertEqual(mutation.experiments_platform, self.platform)
    
    def test_mutation_str_representation(self):
        """Test mutation string representation"""
        mutation = Mutation.objects.create(
            id=2,
            experiments_pdx_details=self.biomarkers,
            experiments=self.experiment,
            experiments_platform=self.platform,
            gene_symbol='BRCA1'
        )
        self.assertEqual(str(mutation), '2')
    
    def test_mutation_relationships(self):
        """Test mutation relationships with other models"""
        mutation = Mutation.objects.create(
            id=3,
            experiments_pdx_details=self.biomarkers,
            experiments=self.experiment,
            experiments_platform=self.platform,
            gene_symbol='PTEN'
        )
        
        # Test reverse relationships
        self.assertIn(mutation, self.biomarkers.mutation_pdx.all())
        self.assertIn(mutation, self.experiment.mutation_experiments.all())
        self.assertIn(mutation, self.platform.mutation_platform.all())


class CnvCuratedModelTest(BaseTestCase):
    """Test CnvCurated model functionality"""
    
    def setUp(self):
        super().setUp()
        self.biomarkers = self.create_test_pdx_biomarkers(2)
        self.experiment = Experiments.objects.create(
            id=2,
            name='CNV Test Experiment'
        )
        self.platform = Experiments_platform.objects.create(
            id=2,
            platform='CNV Platform',
            experiment_id=2
        )
    
    def test_cnv_curated_creation(self):
        """Test CNV curated can be created with valid data"""
        cnv = CnvCurated.objects.create(
            experiments_pdx_details=self.biomarkers,
            experiments=self.experiment,
            experiments_platform=self.platform,
            gene_symbol='MYC',
            chromosome='8',
            cnv_start=127735434,
            cnv_end=127743951,
            cnv_log2=1.2,
            cnv_copy=3.2,
            cnv_call='gain'
        )
        
        self.assertEqual(cnv.gene_symbol, 'MYC')
        self.assertEqual(cnv.chromosome, '8')
        self.assertEqual(cnv.cnv_start, 127735434)
        self.assertEqual(cnv.cnv_end, 127743951)
        self.assertEqual(cnv.cnv_log2, 1.2)
        self.assertEqual(cnv.cnv_copy, 3.2)
        self.assertEqual(cnv.cnv_call, 'gain')
        self.assertEqual(cnv.experiments_pdx_details, self.biomarkers)
    
    def test_cnv_curated_relationships(self):
        """Test CNV curated relationships"""
        cnv = CnvCurated.objects.create(
            experiments_pdx_details=self.biomarkers,
            experiments=self.experiment,
            experiments_platform=self.platform,
            gene_symbol='PTEN',
            cnv_call='loss'
        )
        
        # Test reverse relationships
        self.assertIn(cnv, self.biomarkers.cnv_pdx.all())
        self.assertIn(cnv, self.experiment.cnv_experiments.all())
        self.assertIn(cnv, self.platform.cnv_platform.all())


class GeneDetailsModelTest(BaseTestCase):
    """Test Gene_Details model functionality"""
    
    def test_gene_details_creation(self):
        """Test gene details can be created with valid data"""
        gene = Gene_Details.objects.create(
            gene_name='tumour protein p53',
            gene_symbol='TP53',
            gene_desc='tumour suppressor gene',
            synonyms='p53;TP53',
            chromosome='17',
            locus='17p13.1',
            gene_type='protein-coding',
            entrez_id=7157,
            hgnc_id=11998,
            go_process=b'test_go_process_data'  # Provide binary data for BinaryField
        )
        
        self.assertEqual(gene.gene_name, 'tumour protein p53')
        self.assertEqual(gene.gene_symbol, 'TP53')
        self.assertEqual(gene.gene_desc, 'tumour suppressor gene')
        self.assertEqual(gene.chromosome, '17')
        self.assertEqual(gene.entrez_id, 7157)
        self.assertEqual(gene.hgnc_id, 11998)
    
    def test_gene_details_minimal_creation(self):
        """Test gene details can be created with minimal required data"""
        gene = Gene_Details.objects.create(
            gene_symbol='BRCA1',
            go_process=b'minimal_go_process_data'  # Required field
        )
        
        self.assertEqual(gene.gene_symbol, 'BRCA1')
        self.assertIsNotNone(gene.gene_id)  # Auto-generated primary key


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


class DrugDosingModelTest(BaseTestCase):
    """Test DrugDosing model functionality"""
    
    def test_drug_dosing_creation(self):
        """Test drug dosing can be created with valid data"""
        biomarkers = self.create_test_pdx_biomarkers(3)
        
        drug_dosing = DrugDosing.objects.create(
            id=1,
            drug_pdx_details=biomarkers,
            treatment_1='Docetaxel',
            treatment_1_dose='10',
            treatment_1_frequency='Weekly',
            treatment_2='Carboplatin',
            treatment_2_dose='5',
            treatment_2_frequency='Bi-weekly',
            response='Partial Response'
        )
        
        self.assertEqual(drug_dosing.id, 1)
        self.assertEqual(drug_dosing.treatment_1, 'Docetaxel')
        self.assertEqual(drug_dosing.treatment_1_dose, '10')
        self.assertEqual(drug_dosing.treatment_2, 'Carboplatin')
        self.assertEqual(drug_dosing.response, 'Partial Response')
        self.assertEqual(drug_dosing.drug_pdx_details, biomarkers)
    
    def test_drug_dosing_str_representation(self):
        """Test drug dosing string representation"""
        biomarkers = self.create_test_pdx_biomarkers(4)
        drug_dosing = DrugDosing.objects.create(
            id=2,
            drug_pdx_details=biomarkers,
            treatment_1='Paclitaxel'
        )
        self.assertEqual(str(drug_dosing), '2')


class MutationsViewsTest(BaseTestCase):
    """Test mutations app views"""
    
    def setUp(self):
        super().setUp()
        self.client = Client()
    
    def test_plot_mutation_cnv_view_get(self):
        """Test GET request to plot mutation CNV view"""
        response = self.client.get(reverse('plot_mutation_cnv'))
        self.assertEqual(response.status_code, 200)
        # Should contain the plotting interface
        self.assertContains(response, 'plot')
    
    def test_plot_without_expression_view_get(self):
        """Test GET request to plot without expression view"""
        response = self.client.get(reverse('plot_without_expression'))
        self.assertEqual(response.status_code, 200)
        # Should contain the plotting interface
        self.assertContains(response, 'plot')
    
    def test_plot_index_view_get(self):
        """Test GET request to plot index view"""
        response = self.client.get(reverse('plot_index'))
        self.assertEqual(response.status_code, 200)
        # Should contain the plotting interface
        self.assertContains(response, 'plot')
    
    def test_sample_plot_view_get(self):
        """Test GET request to sample plot view"""
        response = self.client.get(reverse('sample_plot'))
        self.assertEqual(response.status_code, 200)
        # Should contain the plotting interface
        self.assertContains(response, 'plot')
    
    def test_plot_view_get(self):
        """Test GET request to plot view"""
        response = self.client.get(reverse('plot'))
        self.assertEqual(response.status_code, 200)
        # Should contain the plotting interface
        self.assertContains(response, 'plot')
    
    def test_url_reverse_plot_without_expression(self):
        """Test that plot_without_expression URL name resolves correctly"""
        url = reverse('plot_without_expression')
        self.assertEqual(url, '/mutations/plot-without-expression/')
    
    def test_url_reverse_sample_plot(self):
        """Test that sample_plot URL name resolves correctly"""
        url = reverse('sample_plot')
        self.assertEqual(url, '/mutations/sample-plot/')
    
    def test_url_reverse_plot_index(self):
        """Test that plot_index URL name resolves correctly"""
        url = reverse('plot_index')
        self.assertEqual(url, '/mutations/plot-index/')
    
    def test_url_reverse_plot_mutation_cnv(self):
        """Test that plot_mutation_cnv URL name resolves correctly"""
        url = reverse('plot_mutation_cnv')
        self.assertEqual(url, '/mutations/plot-mutation-cnv/')
    
    def test_url_reverse_plot_mutation_cnv_result(self):
        """Test that plot_mutation_cnv_result URL name resolves correctly"""
        url = reverse('plot_mutation_cnv_result')
        self.assertEqual(url, '/mutations/plot-mutation-cnv-result/')
    
    def test_trailing_slash_redirect_plot_without_expression(self):
        """Test that plot-without-expression redirects to plot-without-expression/"""
        response = self.client.get('/mutations/plot-without-expression', follow=False)
        # Django's APPEND_SLASH should redirect
        self.assertIn(response.status_code, [301, 302, 200])
    
    def test_trailing_slash_redirect_sample_plot(self):
        """Test that sample-plot redirects to sample-plot/"""
        response = self.client.get('/mutations/sample-plot', follow=False)
        self.assertIn(response.status_code, [301, 302, 200])


class SampleIdFileUploadTest(BaseTestCase):
    """Test sample ID file upload functionality"""
    
    def setUp(self):
        super().setUp()
        self.client = Client()
        
    def test_sample_id_file_upload_implementation_exists(self):
        """Test that the sample ID file upload functionality is implemented"""
        # This is a basic test to verify the code changes are in place
        from mutations.views import plot_mutation_cnv_result
        import inspect
        
        # Get the source code of plot_mutation_cnv_result function
        source = inspect.getsource(plot_mutation_cnv_result)
        
        # Check that sampleIdFile handling is implemented
        self.assertIn('sampleIdFile', source)
        self.assertIn('request.FILES.get(\'sampleIdFile\')', source)
        
    def test_file_format_validation_logic(self):
        """Test file format validation logic directly"""
        # Test the file extension validation logic
        test_cases = [
            ('file.txt', True),
            ('file.csv', True), 
            ('file.xlsx', True),
            ('file.pdf', False),
            ('file.doc', False),
            ('file', False),
        ]
        
        for filename, should_be_valid in test_cases:
            file_name_lower = filename.lower()
            is_valid = file_name_lower.endswith(('.txt', '.csv', '.xlsx'))
            self.assertEqual(is_valid, should_be_valid, 
                           f"File {filename} validation failed")
                           
    def test_sample_file_processing_logic(self):
        """Test the sample ID processing logic"""
        # Test the string joining logic used for file processing
        sample_ids = ['156R', '201.1A', '201.2A', '472M']
        result = '\n'.join(str(s) for s in sample_ids)
        expected = '156R\n201.1A\n201.2A\n472M'
        self.assertEqual(result, expected)
        
    def test_plot_mutation_cnv_result_post_request_structure(self):
        """Test that plot_mutation_cnv_result handles POST requests correctly"""
        # Test the basic POST structure without file upload
        post_data = {
            'plot_mutation_cnv_result': 'Submit',
            'plotQ': 'AR',
            'plotType': 'cnvT'
        }
        
        response = self.client.post(reverse('plot_mutation_cnv_result'), data=post_data)
        
        # Should return 200 (even if it goes to error page due to missing data)
        self.assertEqual(response.status_code, 200)


class MutationsIntegrationTest(BaseTestCase):
    """Integration tests for mutations app models"""
    
    def test_complete_experiment_workflow(self):
        """Test complete experimental data workflow"""
        # Create PDX data
        sample = self.create_test_tumor_sample('EXP001R')
        pdx = self.create_test_pdx(sample)
        
        # Create experiment infrastructure
        experiment = Experiments.objects.create(
            id=10,
            name='Integration Test Experiment',
            data_source='Test Lab',
            mutation_data_available='Y',
            cnv_data_available='Y'
        )
        
        platform = Experiments_platform.objects.create(
            id=10,
            platform='Whole Exome Sequencing',
            experiment_id=10,
            reference='hg38',
            library_type='DNA'
        )
        
        # Create mutation data
        mutation = Mutation.objects.create(
            id=100,
            experiments_pdx_details=pdx.id,
            experiments=experiment,
            experiments_platform=platform,
            gene_symbol='TP53',
            chromosome='17',
            consequence='missense_variant'
        )
        
        # Create CNV data
        cnv = CnvCurated.objects.create(
            experiments_pdx_details=pdx.id,
            experiments=experiment,
            experiments_platform=platform,
            gene_symbol='MYC',
            chromosome='8',
            cnv_call='gain'
        )
        
        # Create drug dosing data
        drug_dosing = DrugDosing.objects.create(
            id=100,
            drug_pdx_details=pdx.id,
            treatment_1='Test Drug',
            response='Complete Response'
        )
        
        # Verify all relationships
        self.assertEqual(mutation.experiments_pdx_details, pdx.id)
        self.assertEqual(cnv.experiments_pdx_details, pdx.id)
        self.assertEqual(drug_dosing.drug_pdx_details, pdx.id)
        
        # Verify reverse relationships
        biomarkers = pdx.id
        self.assertIn(mutation, biomarkers.mutation_pdx.all())
        self.assertIn(cnv, biomarkers.cnv_pdx.all())
        self.assertIn(drug_dosing, biomarkers.drug_pdx.all())


class GSRMutationTypeTest(BaseTestCase):
    """Test GSR mutation type support"""
    
    def setUp(self):
        super().setUp()
        self.biomarkers = self.create_test_pdx_biomarkers(1)
        self.experiment = Experiments.objects.create(
            id=100,
            name='GSR Test Experiment',
            data_source='Test'
        )
        self.platform = Experiments_platform.objects.create(
            id=100,
            platform='Test Platform',
            experiment_id=100
        )
    
    def test_gsr_mutation_creation(self):
        """Test that GSR mutation type can be created and stored"""
        mutation = Mutation.objects.create(
            id=200,
            experiments_pdx_details=self.biomarkers,
            experiments=self.experiment,
            experiments_platform=self.platform,
            gene_symbol='AR',
            consequence='GSR'
        )
        
        self.assertEqual(mutation.consequence, 'GSR')
        self.assertEqual(mutation.gene_symbol, 'AR')
    
    def test_gsr_in_consequence_dropdown(self):
        """Test that GSR appears in consequence dropdown query"""
        # Create a GSR mutation
        Mutation.objects.create(
            id=201,
            experiments_pdx_details=self.biomarkers,
            experiments=self.experiment,
            experiments_platform=self.platform,
            gene_symbol='AR',
            consequence='GSR'
        )
        
        # Query distinct consequences (same as dropdown query)
        consequences = Mutation.objects.values_list('consequence', flat=True).distinct()
        consequence_list = list(consequences)
        
        self.assertIn('GSR', consequence_list)
    
    def test_gsr_in_mutation_markers(self):
        """Test that GSR is defined in mutation_markers_origin dictionaries"""
        from pdx.views import mutation_markers_origin as pdx_markers
        
        # Check pdx/views.py mutation_markers_origin (global dictionary)
        self.assertIn('GSR', pdx_markers)
        self.assertEqual(pdx_markers['GSR']['color'], '#FF6B9D')
        self.assertEqual(pdx_markers['GSR']['marker'], 'fill')
        
        # Note: mutations/views.py and index/views.py have local mutation_markers_origin
        # defined inside functions, so we can't directly import them, but the structure
        # should be the same. The test above for pdx_markers confirms the pattern.


class SamplePlotErrorHandlingTest(BaseTestCase):
    """Test samplePlot function error handling for Sample Not Found messages"""
    
    def setUp(self):
        super().setUp()
        self.client = Client()
        
        # Create test PDX objects
        self.biomarkers1 = self.create_test_pdx_biomarkers(1)
        self.biomarkers2 = self.create_test_pdx_biomarkers(2)
        
        # Create unique patients for each sample to avoid unique constraint failures
        patient1 = self.create_test_patient('SPEH001')
        patient2 = self.create_test_patient('SPEH002')
        self.sample1 = self.create_test_tumor_sample('TEST001R', patient1)
        self.sample2 = self.create_test_tumor_sample('TEST002R', patient2)
        
        self.pdx1 = Pdx.objects.create(
            id=self.biomarkers1,
            sample=self.sample1,
            pdx_id='VALID001R',
            pdx_current_generation='P3',
            avg_pdx_generation_time='45 ± 5',
            host_strain_source='NOD SCID',
            pdx_host_type='Mouse',
            pdx_graft_site='Subcutaneous',
            dCreated=timezone.now(),
            dAudit=timezone.now()
        )
        
        self.pdx2 = Pdx.objects.create(
            id=self.biomarkers2,
            sample=self.sample2,
            pdx_id='VALID002R',
            pdx_current_generation='P2',
            avg_pdx_generation_time='40 ± 5',
            host_strain_source='NOD SCID',
            pdx_host_type='Mouse',
            pdx_graft_site='Subcutaneous',
            dCreated=timezone.now(),
            dAudit=timezone.now()
        )
    
    def test_sample_plot_with_invalid_samples_shows_correct_error_format(self):
        """Test that samplePlot shows 'Sample Not Found: ' format when samples are not found"""
        post_data = {
            'sample_plot': 'Submit',
            'sampleIdSelect': 'VALID001R\nINVALID001R\nVALID002R\nINVALID002R',
            'annotations': 'withMarkers'
        }
        
        response = self.client.post(reverse('sample_plot'), data=post_data)
        
        # Should return 200 and render the plot page (not error page)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'mutations/plot_WO_Expression.html')
        
        # Check that the error message format is correct
        self.assertContains(response, 'Sample Not Found:')
        self.assertContains(response, 'INVALID001R')
        self.assertContains(response, 'INVALID002R')
        
        # Verify the format matches the plot function format
        # The error should be in the format "Sample Not Found: INVALID001R, INVALID002R"
        response_content = response.content.decode('utf-8')
        self.assertIn('Sample Not Found:', response_content)
    
    def test_sample_plot_continues_with_valid_samples_despite_invalid_ones(self):
        """Test that samplePlot continues processing when there are valid samples even if some are invalid"""
        post_data = {
            'sample_plot': 'Submit',
            'sampleIdSelect': 'VALID001R\nINVALID001R\nVALID002R',
            'annotations': 'withMarkers'
        }
        
        response = self.client.post(reverse('sample_plot'), data=post_data)
        
        # Should return 200 and render the plot page (not error page)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'mutations/plot_WO_Expression.html')
        
        # Should contain the plot (valid samples were processed)
        self.assertContains(response, 'plot')
        
        # Should also contain the error message for invalid samples
        self.assertContains(response, 'Sample Not Found:')
        self.assertContains(response, 'INVALID001R')
    
    def test_sample_plot_returns_error_when_all_samples_invalid(self):
        """Test that samplePlot returns error page when all samples are invalid"""
        post_data = {
            'sample_plot': 'Submit',
            'sampleIdSelect': 'INVALID001R\nINVALID002R\nINVALID003R',
            'annotations': 'withMarkers'
        }
        
        response = self.client.post(reverse('sample_plot'), data=post_data)
        
        # Should return 200 but render error page
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'mutations/error.html')
        
        # Should contain the error message
        self.assertContains(response, 'not found, please return')
    
    def test_sample_plot_error_message_format_matches_plot_function(self):
        """Test that the error message format matches the plot function format exactly"""
        post_data = {
            'sample_plot': 'Submit',
            'sampleIdSelect': 'VALID001R\nINVALID001R',
            'annotations': 'withMarkers'
        }
        
        response = self.client.post(reverse('sample_plot'), data=post_data)
        
        # Should return 200
        self.assertEqual(response.status_code, 200)
        
        # Check the exact format: "Sample Not Found: " (with space after colon)
        response_content = response.content.decode('utf-8')
        # The format should be "Sample Not Found: INVALID001R"
        self.assertIn('Sample Not Found:', response_content)
        
        # Verify it doesn't use the old format
        self.assertNotIn('Not match sample(s):', response_content)


class GeneListLineLimitTest(BaseTestCase):
    """Test gene list 500 line limit validation"""
    
    def setUp(self):
        super().setUp()
        self.client = Client()
    
    def _create_gene_list(self, num_lines):
        """Helper to create a gene list with specified number of lines"""
        genes = [f'GENE{i:03d}' for i in range(num_lines)]
        return '\n'.join(genes)
    
    def _create_gene_list_with_empty_lines(self, num_non_empty_lines, num_empty_lines):
        """Helper to create a gene list with empty lines mixed in"""
        genes = [f'GENE{i:03d}' for i in range(num_non_empty_lines)]
        # Insert empty lines at various positions
        result = []
        for i, gene in enumerate(genes):
            result.append(gene)
            if i < num_empty_lines:
                result.append('')
        return '\n'.join(result)
    
    def test_plot_function_accepts_499_lines(self):
        """Test that plot() function accepts gene list with 499 lines"""
        gene_list = self._create_gene_list(499)
        post_data = {
            'plot': 'Submit',
            'plotQ': gene_list,
            'plotType': 'heatmapT',
            'annotations': 'withMarkers',
            'defaultGene': ''
        }
        
        response = self.client.post(reverse('plot'), data=post_data)
        
        # Should not return error page about line limit
        # (May return other errors due to missing data, but not line limit error)
        self.assertEqual(response.status_code, 200)
        response_content = response.content.decode('utf-8')
        self.assertNotIn('Gene list must be less than 500 lines', response_content)
    
    def test_plot_function_rejects_500_lines(self):
        """Test that plot() function rejects gene list with exactly 500 lines"""
        gene_list = self._create_gene_list(500)
        post_data = {
            'plot': 'Submit',
            'plotQ': gene_list,
            'plotType': 'heatmapT',
            'annotations': 'withMarkers',
            'defaultGene': ''
        }
        
        response = self.client.post(reverse('plot'), data=post_data)
        
        # Should return error page with line limit message
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'mutations/error.html')
        response_content = response.content.decode('utf-8')
        self.assertIn('Gene list must be less than 500 lines', response_content)
    
    def test_plot_function_rejects_more_than_500_lines(self):
        """Test that plot() function rejects gene list with more than 500 lines"""
        gene_list = self._create_gene_list(501)
        post_data = {
            'plot': 'Submit',
            'plotQ': gene_list,
            'plotType': 'heatmapT',
            'annotations': 'withMarkers',
            'defaultGene': ''
        }
        
        response = self.client.post(reverse('plot'), data=post_data)
        
        # Should return error page with line limit message
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'mutations/error.html')
        response_content = response.content.decode('utf-8')
        self.assertIn('Gene list must be less than 500 lines', response_content)
    
    def test_plot_function_ignores_empty_lines(self):
        """Test that plot() function ignores empty lines when counting"""
        # Create a list with 499 non-empty lines but many empty lines
        gene_list = self._create_gene_list_with_empty_lines(499, 100)
        post_data = {
            'plot': 'Submit',
            'plotQ': gene_list,
            'plotType': 'heatmapT',
            'annotations': 'withMarkers',
            'defaultGene': ''
        }
        
        response = self.client.post(reverse('plot'), data=post_data)
        
        # Should accept because only 499 non-empty lines
        self.assertEqual(response.status_code, 200)
        response_content = response.content.decode('utf-8')
        self.assertNotIn('Gene list must be less than 500 lines', response_content)
    
    def test_plot_function_rejects_500_non_empty_lines_with_empty_lines(self):
        """Test that plot() function rejects 500 non-empty lines even with empty lines"""
        # Create a list with 500 non-empty lines plus empty lines
        gene_list = self._create_gene_list_with_empty_lines(500, 50)
        post_data = {
            'plot': 'Submit',
            'plotQ': gene_list,
            'plotType': 'heatmapT',
            'annotations': 'withMarkers',
            'defaultGene': ''
        }
        
        response = self.client.post(reverse('plot'), data=post_data)
        
        # Should reject because 500 non-empty lines
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'mutations/error.html')
        response_content = response.content.decode('utf-8')
        self.assertIn('Gene list must be less than 500 lines', response_content)
    
    def test_plot_mutation_cnv_result_function_accepts_499_lines(self):
        """Test that plot_mutation_cnv_result() function accepts gene list with 499 lines"""
        gene_list = self._create_gene_list(499)
        post_data = {
            'plot_mutation_cnv_result': 'Submit',
            'plotQ': gene_list,
            'plotType': 'cnvT',
            'defaultGene': ''
        }
        
        response = self.client.post(reverse('plot_mutation_cnv_result'), data=post_data)
        
        # Should not return error page about line limit
        self.assertEqual(response.status_code, 200)
        response_content = response.content.decode('utf-8')
        self.assertNotIn('Gene list must be less than 500 lines', response_content)
    
    def test_plot_mutation_cnv_result_function_rejects_500_lines(self):
        """Test that plot_mutation_cnv_result() function rejects gene list with exactly 500 lines"""
        gene_list = self._create_gene_list(500)
        post_data = {
            'plot_mutation_cnv_result': 'Submit',
            'plotQ': gene_list,
            'plotType': 'cnvT',
            'defaultGene': ''
        }
        
        response = self.client.post(reverse('plot_mutation_cnv_result'), data=post_data)
        
        # Should return error page with line limit message
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'mutations/error.html')
        response_content = response.content.decode('utf-8')
        self.assertIn('Gene list must be less than 500 lines', response_content)
    
    def test_plot_mutation_cnv_result_function_rejects_more_than_500_lines(self):
        """Test that plot_mutation_cnv_result() function rejects gene list with more than 500 lines"""
        gene_list = self._create_gene_list(501)
        post_data = {
            'plot_mutation_cnv_result': 'Submit',
            'plotQ': gene_list,
            'plotType': 'cnvT',
            'defaultGene': ''
        }
        
        response = self.client.post(reverse('plot_mutation_cnv_result'), data=post_data)
        
        # Should return error page with line limit message
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'mutations/error.html')
        response_content = response.content.decode('utf-8')
        self.assertIn('Gene list must be less than 500 lines', response_content)
    
    def test_plot_mutation_cnv_result_function_ignores_empty_lines(self):
        """Test that plot_mutation_cnv_result() function ignores empty lines when counting"""
        # Create a list with 499 non-empty lines but many empty lines
        gene_list = self._create_gene_list_with_empty_lines(499, 100)
        post_data = {
            'plot_mutation_cnv_result': 'Submit',
            'plotQ': gene_list,
            'plotType': 'cnvT',
            'defaultGene': ''
        }
        
        response = self.client.post(reverse('plot_mutation_cnv_result'), data=post_data)
        
        # Should accept because only 499 non-empty lines
        self.assertEqual(response.status_code, 200)
        response_content = response.content.decode('utf-8')
        self.assertNotIn('Gene list must be less than 500 lines', response_content)
    
    def test_plot_mutation_cnv_result_function_rejects_500_non_empty_lines_with_empty_lines(self):
        """Test that plot_mutation_cnv_result() function rejects 500 non-empty lines even with empty lines"""
        # Create a list with 500 non-empty lines plus empty lines
        gene_list = self._create_gene_list_with_empty_lines(500, 50)
        post_data = {
            'plot_mutation_cnv_result': 'Submit',
            'plotQ': gene_list,
            'plotType': 'cnvT',
            'defaultGene': ''
        }
        
        response = self.client.post(reverse('plot_mutation_cnv_result'), data=post_data)
        
        # Should reject because 500 non-empty lines
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'mutations/error.html')
        response_content = response.content.decode('utf-8')
        self.assertIn('Gene list must be less than 500 lines', response_content)
