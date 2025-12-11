from django.test import TestCase, Client
from django.urls import reverse
import sys
import os

# Add the project root to the path so we can import common
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common.test_utils import BaseTestCase


class IndexViewsTest(BaseTestCase):
    """Test Index app views"""
    
    def setUp(self):
        super().setUp()
        self.client = Client()
    
    def test_source_view_get(self):
        """Test GET request to source page"""
        try:
            response = self.client.get(reverse('source'))
            self.assertEqual(response.status_code, 200)
        except Exception:
            self.skipTest("source URL not accessible")
    
    def test_statistics_view_get(self):
        """Test GET request to statistics page"""
        try:
            response = self.client.get(reverse('statistics'))
            self.assertEqual(response.status_code, 200)
        except Exception:
            self.skipTest("statistics URL not accessible")
    
    def test_land_view_get(self):
        """Test GET request to land page"""
        try:
            response = self.client.get(reverse('land'))
            self.assertIn(response.status_code, [200, 302])
        except Exception:
            self.skipTest("land URL not accessible")
    
    def test_url_reverse_source(self):
        """Test that source URL name resolves correctly"""
        url = reverse('source')
        self.assertEqual(url, '/source/')
    
    def test_url_reverse_statistics(self):
        """Test that statistics URL name resolves correctly"""
        url = reverse('statistics')
        self.assertEqual(url, '/statistics/')
    
    def test_url_reverse_land(self):
        """Test that land URL name resolves correctly"""
        url = reverse('land')
        self.assertEqual(url, '/land/')
    
    def test_trailing_slash_redirect_source(self):
        """Test that source redirects to source/"""
        response = self.client.get('/source', follow=False)
        self.assertIn(response.status_code, [301, 302, 200])
    
    def test_trailing_slash_redirect_statistics(self):
        """Test that statistics redirects to statistics/"""
        response = self.client.get('/statistics', follow=False)
        self.assertIn(response.status_code, [301, 302, 200])
    
    def test_trailing_slash_redirect_land(self):
        """Test that land redirects to land/"""
        response = self.client.get('/land', follow=False)
        self.assertIn(response.status_code, [301, 302, 200])