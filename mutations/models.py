from django.db import models
from django.db.models.functions import Length
from pdx.models import Pdx,PdxBiomarkers


# Create your models here.
class Experiments_platform (models.Model):
    """
    Autoincrement ID exists in SQL table, noted as platform_id
    Experiment Id is type int
    platform is type char eg "Targeted Twist Panel"
    """
    #id = models.AutoField(primary_key=True) 
    id = models.IntegerField(unique=True, verbose_name='Platfrom Id',primary_key=True,db_column='id')  # primary key eg 1,2,3,4,
    platform = models.CharField(max_length=35, blank=True, null=True, verbose_name='Platfrom') #eg Targeted Twist Panel
    experiment_id= models.IntegerField(unique=True, verbose_name='Experiment Id',db_column='experiment_id')  # eg lab id 1
    reference= models.CharField(max_length=35, blank=True, null=True, verbose_name='Reference') #eg Targeted Twist Panel
    library_type = models.CharField(max_length=35, blank=True, null=True, verbose_name='Library Type') #eg Targeted Twist Panel
    instrument_type = models.CharField(max_length=35, blank=True, null=True, verbose_name='Instrument Type') #eg Targeted Twist Panel
    
    
    class Meta:
        db_table = 'experiments_platform'
        verbose_name = 'Experiments Platform'
        verbose_name_plural = 'Experiments Platform'
        

    def __str__(self):
        return f"{self.id}"

class Experiments(models.Model):
    """
    Experiment ID is the unique 
    """
    id = models.IntegerField(unique=True,primary_key=True,db_column='id')  # primary key eg 1,2,3,4,
    name= models.CharField(max_length=35, blank=True, null=True, verbose_name='Experiment Name') #eg MURAL Prostate Cancer PDX collection
    data_source=models.CharField(max_length=35, blank=True, null=True, verbose_name='Data Source') #eg MURAL Prostate Cancer PDX collection
    genomic_data_available= models.CharField(max_length=1,blank=True, null=True)
    transcriptomic_bulk_data_available=models.CharField(max_length=1,blank=True, null=True)
    mutation_data_available=models.CharField(max_length=1,blank=True, null=True)
    cnv_data_available=models.CharField(max_length=1,blank=True, null=True)
    public_data_available=models.CharField(max_length=1,blank=True, null=True)
    pubmed_id=models.CharField(max_length=1,blank=True, null=True)

    class Meta:
        db_table = 'experiments'
        verbose_name = 'Experiments'
        verbose_name_plural = 'Experiments'
    def __str__(self):
        return f"{self.id}"

class Mutation (models.Model):
    """
    Mutation is related to the Pdx table
    One experiments has a 
    """
    id = models.IntegerField(unique=True,primary_key=True,db_column='id')  # primary key eg 1,2,3,4,
   
    experiments_pdx_details = models.ForeignKey('pdx.PdxBiomarkers',on_delete = models.CASCADE, db_column='experiments_pdx_details_id',verbose_name='Experiments Pdx Details Id',related_name="mutation_pdx")  # eg 4,7,8,9
    experiments = models.ForeignKey('Experiments',on_delete=models.CASCADE, db_column='experiments_id',verbose_name='Experiments  Id',related_name="mutation_experiments")  # eg 1
    experiments_platform = models.ForeignKey('Experiments_platform',on_delete=models.CASCADE, db_column='experiments_platform_id', verbose_name='Experiments Platform Id',related_name="mutation_platform") #eg 1, 2
   
    gene = models.ForeignKey(
        'Gene_Details_All',
        on_delete=models.PROTECT,
        db_column='gene_id',
        null=True,
        blank=True,
        related_name='mutations',
        verbose_name='Gene',
        help_text='Foreign key to gene_details table'
    )
    gene_symbol = models.CharField(max_length=31, blank=True, null=True, db_index=True, verbose_name='Gene Symbol') #eg 'PCDH11X','SMAD2'
    chromosome = models.CharField(max_length=20, blank=True, null=True, verbose_name='Chromosome') #eg X,18,17
     #experiments_platform_id = models.ForeignKey(Experiment_platform, models.CASCADE, db_column='experiements_platform_id', related_name='related_platform', verbose_name='Experiment Platform') #eg 1, 2,12
    position = models.IntegerField(blank=True, null=True, verbose_name='POS')
    reference = models.CharField(max_length=20, blank=True, null=True, verbose_name='REF') #eg X,18,17
    alternate = models.CharField(max_length=20, blank=True, null=True, verbose_name='ALT') #eg X,18,17
    total_read_depth = models.IntegerField(blank=True, null=True, verbose_name='Depth')
    alternate_allele_frequency = models.FloatField(blank=True, null=True,default=None, verbose_name='ALT_FREQ')
    consequence = models.CharField(max_length=50, blank=True, null=True, verbose_name='Consequence') #eg X,18,17
    hgvsc = models.CharField(max_length=30, blank=True, null=True, verbose_name='HGSVc') #eg X,18,17
    hgvsp= models.CharField(max_length=30, blank=True, null=True, verbose_name=' HGVSp') #eg X,18,17
    exon= models.CharField(max_length=20, blank=True, null=True, verbose_name='Exon') #eg X,18,17
    db_snp_id =models.CharField(max_length=20, blank=True, null=True, verbose_name='DB SNP ID') #eg X,18,17
    cosmic_id = models.TextField(db_column='cosmic_id',blank=True)
    gnomad_af =models.CharField(max_length=20, blank=True, null=True, verbose_name='gnomAD_AF') #eg X,18,17
    cadd_phred=models.CharField(max_length=20, blank=True, null=True, verbose_name='CADD_PHRED') #eg X,18,17
    clinvar_clinsig = models.CharField(max_length=20, blank=True, null=True, verbose_name='Clinvar_clnsig') #eg X,18,17 significance
   
 
    class Meta:
        db_table = 'mutations_curated'
        verbose_name = 'Mutations Curated'
        verbose_name_plural = 'Mutations Curated'
        indexes = [
            models.Index(fields=['gene_id'], name='mutations_gene_id_idx'),
            models.Index(fields=['gene_symbol'], name='mutations_gene_symbol_idx'),
        ]
    
    def __str__(self):
        return f"{self.id}"



class CnvCurated(models.Model):
    """
    Each cnv entry has a one-to-one associated with an experiment sample.
    They share the same unique ID.
    If the sample is deleted, the curated entry is also deleted.
    """
    id = models.AutoField(primary_key=True,default=0) #1,2,3
    experiments_pdx_details = models.ForeignKey('pdx.PdxBiomarkers',on_delete= models.CASCADE,default=0,  db_column='experiments_pdx_details_id',verbose_name='Experiments Pdx Details Id',related_name="cnv_pdx")  # eg 4,7,8,9
    experiments = models.ForeignKey('Experiments',on_delete=models.CASCADE,default=0, db_column='experiments_id',verbose_name='Experiments  Id',related_name="cnv_experiments")  # eg 1
    experiments_platform = models.ForeignKey('Experiments_platform',on_delete=models.CASCADE,default=0, db_column='experiments_platform_id', verbose_name='Experiments Platform Id',related_name="cnv_platform") #eg 1, 2
    
    gene = models.ForeignKey(
        'Gene_Details_All',
        on_delete=models.PROTECT,
        db_column='gene_id',
        null=True,
        blank=True,
        related_name='cnv_records',
        verbose_name='Gene',
        help_text='Foreign key to gene_details table'
    )
    gene_symbol = models.CharField(max_length=31, blank=True, null=True, db_index=True, verbose_name='Gene Symbol') #eg 'PCDH11X','SMAD2'
    chromosome = models.CharField(max_length=20, blank=True, null=True, verbose_name='Chromosome') #eg X,18,17
    
    cnv_start = models.IntegerField(blank=True, null=True, verbose_name='CNV Start')
    cnv_end = models.IntegerField(blank=True, null=True, verbose_name='CNV End')
    cnv_log2 = models.FloatField(blank=True, null=True, verbose_name='CNV Log2')
    cnv_copy = models.FloatField(blank=True, null=True, verbose_name='CNV Copy')
    cnv_call = models.CharField(max_length=11, blank=True, null=True, verbose_name='CNV Call')

    class Meta:
        db_table = 'cnv_curated'
        verbose_name = 'CNV'
        verbose_name_plural = 'CNV Details'
        indexes = [
            models.Index(fields=['gene_id'], name='cnv_gene_id_idx'),
            models.Index(fields=['gene_symbol'], name='cnv_gene_symbol_idx'),
        ]

    def __str__(self):
        pass

class Gene_Details(models.Model):

    gene_id= models.AutoField(primary_key=True,default=0) #1,2,3
    gene_name= models.CharField(max_length=31, blank=True, null=True, verbose_name='Gene Name') 
    gene_symbol= models.CharField(max_length=31, blank=True, null=True, verbose_name='Gene Symbol') 
    gene_desc= models.CharField(max_length=255, blank=True, null=True, verbose_name='Gene Desc')
    synonyms=models.CharField(max_length=255, blank=True, null=True, verbose_name='synonyms') 
    chromosome=models.CharField(max_length=10, blank=True, null=True, verbose_name='chromosome')
    locus= models.CharField(max_length=10, blank=True, null=True, verbose_name='locus')
    gene_type = models.CharField(max_length=25, blank=True, null=True, verbose_name='Gene Type')
    entrez_id=models.IntegerField(blank=True, null=True, verbose_name='Entrez ID')
    hgnc_id=models.IntegerField(blank=True, null=True, verbose_name='HGNC ID')
    ensembl_gene_id=models.CharField(max_length=255, blank=True, null=True, verbose_name='ensembl_gene_id') 
    vega_id=models.CharField(max_length=31, blank=True, null=True, verbose_name='Vega ID') 
    omim_id=models.CharField(max_length=15, blank=True, null=True, verbose_name='OMIM ID') 
    go_process=models.BinaryField(verbose_name='Go Process ',default=None)

   
    class Meta:
        
        db_table = 'gene_details_merged'
        verbose_name = 'Gene'
        verbose_name_plural = 'Gene Details'

    def __str__(self):
        pass

class Gene_Details_All(models.Model):
    """
    Model for the full gene_details table (not merged).
    Contains all genes, not just those with expression data.
    """
    gene_id = models.AutoField(primary_key=True, default=0)
    gene_name = models.CharField(max_length=31, blank=True, null=True, verbose_name='Gene Name')
    gene_symbol = models.CharField(max_length=31, blank=True, null=True, db_index=True, verbose_name='Gene Symbol')
    gene_desc = models.CharField(max_length=255, blank=True, null=True, verbose_name='Gene Desc')
    synonyms = models.CharField(max_length=255, blank=True, null=True, verbose_name='synonyms')
    chromosome = models.CharField(max_length=10, blank=True, null=True, verbose_name='chromosome')
    locus = models.CharField(max_length=10, blank=True, null=True, verbose_name='locus')
    gene_type = models.CharField(max_length=25, blank=True, null=True, verbose_name='Gene Type')
    entrez_id = models.IntegerField(blank=True, null=True, verbose_name='Entrez ID')
    hgnc_id = models.IntegerField(blank=True, null=True, verbose_name='HGNC ID')
    ensembl_gene_id = models.CharField(max_length=255, blank=True, null=True, verbose_name='ensembl_gene_id')
    vega_id = models.CharField(max_length=31, blank=True, null=True, verbose_name='Vega ID')
    omim_id = models.CharField(max_length=15, blank=True, null=True, verbose_name='OMIM ID')
    go_process = models.BinaryField(verbose_name='Go Process', default=None, blank=True, null=True)
    
    class Meta:
        db_table = 'gene_details'
        verbose_name = 'Gene (All)'
        verbose_name_plural = 'Gene Details (All)'
        indexes = [
            models.Index(fields=['gene_symbol'], name='gene_details_symbol_idx'),
        ]
    
    def __str__(self):
        return self.gene_symbol or str(self.gene_id)

class DrugDosing(models.Model):
    """
    DrugDosing is related to the Pdx table
    
    """
    id = models.IntegerField(unique=True,primary_key=True,db_column='id')  # primary key eg 1,2,3,4,
    drug_pdx_details = models.ForeignKey('pdx.PdxBiomarkers',on_delete = models.CASCADE, db_column='drug_pdx_details_id',verbose_name='Drug Pdx Details Id',related_name="drug_pdx")  # eg 4,7,8,9
    treatment_1 = models.CharField(max_length=255, blank=True, null=True, verbose_name='Treatment1') #eg 'Drug1','Drug2'
    treatment_1_dose = models.CharField(max_length=11, blank=True, null=True, verbose_name='Dose (mg/kg)')
    treatment_1_frequency = models.CharField(max_length=11, blank=True, null=True, verbose_name='Frequency')
    treatment_2 = models.CharField(max_length=255, blank=True, null=True, verbose_name='Treatment2') #eg 'Drug1','Drug2'
    treatment_2_dose = models.CharField(max_length=11, blank=True, null=True, verbose_name='Dose (mg/kg)')
    treatment_2_frequency = models.CharField(max_length=11, blank=True, null=True, verbose_name='Frequency')
    response = models.CharField(max_length=30, blank=True, null=True, verbose_name='Response')
    
    
    class Meta:
        db_table = 'drug_dosing_details'
        verbose_name = 'Drug Dosing'
        verbose_name_plural = 'Drug Dosing'
    def __str__(self):
        return f"{self.id}"
