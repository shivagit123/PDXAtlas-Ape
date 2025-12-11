from django.urls import path,re_path
from . import views

urlpatterns = [
    path('browse/', views.PdxOverviewTableView.as_view(), name='overview'),

    path('search-by-id/', views.MutationTableView.as_view(), name='search_by_id'),
    path('search-by-gene/', views.searchByGene, name='search_by_gene'),
    path('gene-result/', views.geneResult, name='gene_result'),
    path('browse-update/', views.CustomView.as_view(), name='browse_update_pdx'),
    path('browse-update/update-data/<str:pdx_id>/<str:sample>/', views.CustomView.findDataResult, name='browse_update_data_tab1'),
    ]


