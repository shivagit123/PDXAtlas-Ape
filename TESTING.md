# Django PDX Testing Guide

## Quick Start

⚠️ **Important**: Activate your virtual environment first!

```bash
# 1. Activate virtual environment
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate     # Windows
cd <Django project here>

# 2. Run all tests
python manage.py test --settings=pmcdb_public.test_settings

# 3. Run specific app tests
python manage.py test clinical --settings=pmcdb_public.test_settings
python manage.py test pdx --settings=pmcdb_public.test_settings  
python manage.py test mutations --settings=pmcdb_public.test_settings
python manage.py test index --settings=pmcdb_public.test_settings
```

## Useful Commands

```bash
# Detailed output
python manage.py test --settings=pmcdb_public.test_settings --verbosity=2

# Stop on first failure (faster debugging)
python manage.py test --settings=pmcdb_public.test_settings --failfast

# Keep test database between runs (faster)
python manage.py test --settings=pmcdb_public.test_settings --keepdb

# Run specific test
python manage.py test clinical.tests.PatientModelTest.test_patient_creation --settings=pmcdb_public.test_settings
```

## What's Being Tested

### Clinical App (`clinical/tests.py`)
- **Models**: Patient, TumorSample, Clinical data creation and relationships
- **Views**: Add patient/sample forms
- **Forms**: Data validation

### PDX App (`pdx/tests.py`)  
- **Models**: PDX and biomarker data
- **Forms**: PDX form validation

### Mutations App (`mutations/tests.py`)
- **Models**: Experimental data (mutations, CNV, gene details, drug dosing)
- **Integration**: Complete experimental workflow

### Index App (`index/tests.py`)
- **Views**: Basic page accessibility (home, statistics, etc.)

## Test Setup

- **Test Database**: Uses fast in-memory SQLite database
- **Test Data**: Helper methods in `common/test_utils.py` create test patients, samples, etc.
- **Isolation**: Tests don't affect your production database

## Adding New Tests

### For Existing Apps
1. Edit the app's `tests.py` file
2. Inherit from `BaseTestCase` to get helper methods
3. Use existing test patterns

### For New Apps  
1. Create `your_app/tests.py`
2. Import and inherit from `BaseTestCase`
3. Add test data creation methods to `common/test_utils.py` if needed

### Example Test
```python
from common.test_utils import BaseTestCase

class MyModelTest(BaseTestCase):
    def test_model_creation(self):
        """Test model can be created"""
        obj = MyModel.objects.create(name='test')
        self.assertEqual(obj.name, 'test')
        self.assertIsNotNone(obj.id)
```

## Troubleshooting

### Common Issues

1. **Virtual Environment**: Always activate your virtual environment first
2. **Import Errors**: Make sure you're using `--settings=pmcdb_public.test_settings`
3. **Test Failures**: Use `--failfast` to stop on first error for faster debugging

### Debugging

```bash
# Detailed output
python manage.py test --settings=pmcdb_public.test_settings --verbosity=2

# Stop on first failure
python manage.py test --settings=pmcdb_public.test_settings --failfast

# Run specific failing test
python manage.py test clinical.tests.PatientModelTest.test_patient_creation --settings=pmcdb_public.test_settings --verbosity=2
```

---

**Need Help?** Check [Django Testing Documentation](https://docs.djangoproject.com/en/stable/topics/testing/) or ask project maintainers.
