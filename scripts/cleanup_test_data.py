#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Standalone Test Data Cleanup Script

This script removes test data from the clinical database.
It can be run independently or via the shell script wrapper.

Usage:
    python cleanup_test_data.py [--dry-run] [--hours N]
    
Examples:
    python cleanup_test_data.py --dry-run          # Show what would be deleted
    python cleanup_test_data.py                    # Delete test data from last 24 hours
    python cleanup_test_data.py --hours 12         # Delete test data from last 12 hours
"""

import os
import sys
import django
import argparse
import logging
from datetime import timedelta

# Add the project root directory to Python path for Django imports
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)
sys.path.insert(0, project_dir)

# Change to project directory for Django to find settings
os.chdir(project_dir)

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pmcdb_public.settings')
django.setup()

# Import Django modules after setup
from django.utils import timezone
from django.db import transaction
from clinical.models import Patient, TumorSample, Clinical
from pdx.models import Pdx, PdxBiomarkers

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TestDataCleaner:
    """Handles cleanup of test data from all clinical tables"""
    
    def __init__(self, dry_run=False, hours_back=24):
        self.dry_run = dry_run
        self.hours_back = hours_back
        self.cutoff_time = timezone.now() - timedelta(hours=hours_back)
        self.deletion_counts = {}
        
    def log_message(self, message, level='info'):
        """Log message to both console and logger"""
        print(message)
        getattr(logger, level)(message)
        
    def clean_pdx_biomarkers(self):
        """Clean up Biomarkers - check if any remain after pdx_details deletion"""
        pdx_biomarkers = PdxBiomarkers.objects.filter(dCreated__gte=self.cutoff_time)
        count = pdx_biomarkers.count()
        
        if self.dry_run:
            self.deletion_counts['pdx_biomarkers'] = count
            if count > 0:
                self.log_message('Would delete {} Biomarkers records'.format(count))
            else:
                self.log_message('No Biomarkers records to delete')
        else:
            # In actual deletion, check if there are any remaining after pdx_details deletion
            if count > 0:
                try:
                    # Try to delete any remaining biomarkers
                    deleted_count, _ = pdx_biomarkers.delete()
                    self.log_message('Deleted {} remaining Biomarkers records (confirmed: {})'.format(count, deleted_count))
                    self.deletion_counts['pdx_biomarkers'] = deleted_count
                except Exception as e:
                    self.log_message('Note: Biomarkers may have been cascade deleted with PDX Details: {}'.format(str(e)), 'info')
                    self.deletion_counts['pdx_biomarkers'] = 0
            else:
                self.log_message('No Biomarkers records to delete')
                self.deletion_counts['pdx_biomarkers'] = 0
            
    def clean_pdx_details(self):
        """Clean up PDX Details (should cascade delete biomarkers)"""
        pdx_details = Pdx.objects.filter(dCreated__gte=self.cutoff_time)
        count = pdx_details.count()
        
        if self.dry_run:
            self.deletion_counts['pdx_details'] = count
            if count > 0:
                self.log_message('Would delete {} PDX Details records'.format(count))
            else:
                self.log_message('No PDX Details records to delete')
        else:
            if count > 0:
                try:
                    # Get biomarkers count before deletion to track cascade
                    biomarkers_before = PdxBiomarkers.objects.filter(dCreated__gte=self.cutoff_time).count()
                    
                    deleted_count, deletion_info = pdx_details.delete()
                    self.log_message('Deleted {} PDX Details records (confirmed: {})'.format(count, deleted_count))
                    
                    # Check if biomarkers were cascade deleted
                    if deletion_info and 'pdx.PdxBiomarkers' in deletion_info:
                        cascade_deleted = deletion_info['pdx.PdxBiomarkers']
                        self.log_message('Cascade deleted {} Biomarkers records'.format(cascade_deleted))
                        # Update the biomarkers count to reflect cascade deletion
                        if hasattr(self, 'deletion_counts') and 'pdx_biomarkers' not in self.deletion_counts:
                            self.deletion_counts['pdx_biomarkers'] = cascade_deleted
                    
                    self.deletion_counts['pdx_details'] = deleted_count
                except Exception as e:
                    self.log_message('Error deleting PDX Details: {}'.format(str(e)), 'error')
                    raise
            else:
                self.log_message('No PDX Details records to delete')
                self.deletion_counts['pdx_details'] = 0
    
    def clean_pdx_tables_together(self):
        """Clean up PDX tables together to handle foreign key constraints"""
        from django.db import connection
        
        # Get counts first
        pdx_biomarkers = PdxBiomarkers.objects.filter(dCreated__gte=self.cutoff_time)
        pdx_details = Pdx.objects.filter(dCreated__gte=self.cutoff_time)
        
        biomarkers_count = pdx_biomarkers.count()
        details_count = pdx_details.count()
        
        self.deletion_counts['pdx_biomarkers'] = biomarkers_count
        self.deletion_counts['pdx_details'] = details_count
        
        if biomarkers_count > 0 or details_count > 0:
            try:
                # Temporarily disable foreign key checks
                with connection.cursor() as cursor:
                    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
                    
                    # Delete biomarkers first
                    if biomarkers_count > 0:
                        biomarkers_deleted, _ = pdx_biomarkers.delete()
                        self.log_message('Deleted {} Biomarkers records (with FK checks disabled)'.format(biomarkers_deleted))
                    
                    # Delete details
                    if details_count > 0:
                        details_deleted, _ = pdx_details.delete()
                        self.log_message('Deleted {} PDX Details records (with FK checks disabled)'.format(details_deleted))
                    
                    # Re-enable foreign key checks
                    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
                    
            except Exception as e:
                # Make sure to re-enable foreign key checks even if there's an error
                try:
                    with connection.cursor() as cursor:
                        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
                except:
                    pass
                self.log_message('Error deleting PDX tables: {}'.format(str(e)), 'error')
                raise
        else:
            self.log_message('No PDX records to delete')
            
    def clean_clinical_details(self):
        """Clean up Clinical Details"""
        clinical_details = Clinical.objects.filter(dCreated__gte=self.cutoff_time)
        count = clinical_details.count()
        self.deletion_counts['clinical_details'] = count
        
        if not self.dry_run and count > 0:
            clinical_details.delete()
            self.log_message('Deleted {} Clinical Details records'.format(count))
        elif count > 0:
            self.log_message('Would delete {} Clinical Details records'.format(count))
        else:
            self.log_message('No Clinical Details records to delete')
            
    def clean_tumor_samples(self):
        """Clean up Tumour Samples"""
        tumor_samples = TumorSample.objects.filter(dCreated__gte=self.cutoff_time)
        count = tumor_samples.count()
        self.deletion_counts['tumor_sample'] = count
        
        if not self.dry_run and count > 0:
            tumor_samples.delete()
            self.log_message('Deleted {} Tumour Sample records'.format(count))
        elif count > 0:
            self.log_message('Would delete {} Tumour Sample records'.format(count))
        else:
            self.log_message('No Tumour Sample records to delete')
            
    def clean_patient_details(self):
        """Clean up Patient Details (this will cascade delete related records)"""
        patients = Patient.objects.filter(dCreated__gte=self.cutoff_time)
        count = patients.count()
        self.deletion_counts['patient_details'] = count
        
        if not self.dry_run and count > 0:
            patients.delete()
            self.log_message('Deleted {} Patient Details records'.format(count))
        elif count > 0:
            self.log_message('Would delete {} Patient Details records'.format(count))
        else:
            self.log_message('No Patient Details records to delete')
            
    def run_cleanup(self):
        """Execute the complete cleanup process"""
        try:
            self.log_message('Starting test data cleanup for records created after {}'.format(self.cutoff_time))
            
            if self.dry_run:
                self.log_message('WARNING: DRY RUN MODE - No data will be deleted')
                # In dry-run, show what would be deleted (order doesn't matter)
                self.clean_pdx_biomarkers()    
                self.clean_pdx_details()       
                self.clean_clinical_details()  
                self.clean_tumor_samples()     
                self.clean_patient_details()   
            else:
                # Use database transaction for actual deletions
                with transaction.atomic():
                    # Special handling for PDX tables due to foreign key constraint
                    self.clean_pdx_tables_together()  # Handle both tables together
                    self.clean_clinical_details()     # May reference tumor_samples or patients
                    self.clean_tumor_samples()        # May reference patients
                    self.clean_patient_details()      # Top-level parent
            
            # Summary
            total_deletions = sum(self.deletion_counts.values())
            
            if self.dry_run:
                self.log_message('DRY RUN SUMMARY: Would delete {} total records'.format(total_deletions))
                for table, count in self.deletion_counts.items():
                    if count > 0:
                        self.log_message('  - {}: {} records'.format(table, count))
            else:
                self.log_message('Successfully deleted {} test records'.format(total_deletions))
                for table, count in self.deletion_counts.items():
                    if count > 0:
                        self.log_message('  - {}: {} records deleted'.format(table, count))
                        
            return total_deletions
            
        except Exception as e:
            error_msg = 'Error during test data cleanup: {}'.format(str(e))
            self.log_message(error_msg, 'error')
            raise

def main():
    """Main function to handle command line arguments and run cleanup"""
    parser = argparse.ArgumentParser(
        description='Clean up test data from clinical database',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be deleted without actually deleting'
    )
    
    parser.add_argument(
        '--hours',
        type=int,
        default=24,
        help='Number of hours back to consider for cleanup (default: 24)'
    )
    
    args = parser.parse_args()
    
    # Validate hours parameter
    if args.hours <= 0:
        print("Error: --hours must be a positive number")
        sys.exit(1)
        
    # Create and run cleaner
    cleaner = TestDataCleaner(dry_run=args.dry_run, hours_back=args.hours)
    
    try:
        total_deleted = cleaner.run_cleanup()
        print("\nCleanup completed successfully!")
        sys.exit(0)
    except Exception as e:
        print("\nCleanup failed: {}".format(e))
        sys.exit(1)

if __name__ == '__main__':
    main()
